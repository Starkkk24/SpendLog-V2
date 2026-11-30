from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIRequestFactory, APITestCase

from .models import Contact, IndividualTransaction, Transaction, TransactionSplit
from .serializers import IndividualTransactionSerializer


class TransactionQueryCountTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user("owner", password="x")
        self.contacts = [
            Contact.objects.create(owner=self.user, name=f"c{i}")
            for i in range(6)
        ]
        self.client.force_authenticate(self.user)

    def create_transaction(self, contact_count, payer_is_user=True):
        contacts = self.contacts[:contact_count]
        transaction_obj = Transaction.objects.create(
            payer_user=self.user if payer_is_user else None,
            payer_contact=None if payer_is_user else contacts[0],
            total_amount=Decimal(10) * (contact_count + 1),
            transaction_datetime=timezone.now(),
        )
        TransactionSplit.objects.create(
            transaction=transaction_obj,
            user=self.user,
            amount=10,
            settled_amount=10 if payer_is_user else 0,
        )
        for index, contact in enumerate(contacts):
            TransactionSplit.objects.create(
                transaction=transaction_obj,
                contact=contact,
                amount=10,
                settled_amount=10 if (not payer_is_user and index == 0) else 0,
            )
        return transaction_obj

    def count_queries(self, path):
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return len(ctx.captured_queries)

    def test_list_query_count_is_constant(self):
        for i in range(5):
            self.create_transaction(2, payer_is_user=i % 2 == 0)
        small = self.count_queries("/transactions/")

        for i in range(45):
            self.create_transaction(2, payer_is_user=i % 2 == 0)
        large = self.count_queries("/transactions/")

        self.assertEqual(small, large)
        self.assertLessEqual(large, 4)

    def test_detail_query_count_is_constant(self):
        few = self.create_transaction(1)
        many = self.create_transaction(5)

        few_count = self.count_queries(f"/transactions/{few.id}/")
        many_count = self.count_queries(f"/transactions/{many.id}/")

        self.assertEqual(few_count, many_count)
        self.assertLessEqual(many_count, 4)

    def test_list_payload_values(self):
        self.create_transaction(1, payer_is_user=True)
        self.create_transaction(1, payer_is_user=False)

        response = self.client.get("/transactions/")
        by_payer = {
            row["payer_user_name"] or row["payer_contact_name"]: row
            for row in response.data
        }

        user_paid = by_payer["owner"]
        self.assertIsNone(user_paid["payer_contact_name"])
        self.assertEqual(user_paid["remaining_amount"], Decimal("10.00"))
        names = {
            split["user_name"] or split["contact_name"]: split
            for split in user_paid["splits"]
        }
        self.assertEqual(set(names), {"owner", "c0"})
        self.assertTrue(names["owner"]["settled"])
        self.assertFalse(names["c0"]["settled"])
        self.assertEqual(names["c0"]["remaining_amount"], Decimal("10.00"))

        contact_paid = by_payer["c0"]
        self.assertIsNone(contact_paid["payer_user_name"])
        self.assertEqual(contact_paid["remaining_amount"], Decimal("10.00"))

    def test_patch_response_reflects_new_and_removed_splits(self):
        transaction_obj = self.create_transaction(2)
        alice, bob, carol = self.contacts[0], self.contacts[1], self.contacts[2]

        response = self.client.patch(
            f"/transactions/{transaction_obj.id}/",
            {
                "total_amount": "40.00",
                "splits": [
                    {"user": self.user.id, "contact": None, "amount": "20.00"},
                    {"user": None, "contact": alice.id, "amount": "10.00"},
                    {"user": None, "contact": carol.id, "amount": "10.00"},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        returned = {
            split["user_name"] or split["contact_name"]: split["amount"]
            for split in response.data["splits"]
        }
        self.assertEqual(
            returned,
            {"owner": "20.00", alice.name: "10.00", carol.name: "10.00"},
        )
        self.assertNotIn(bob.name, returned)

        stored = TransactionSplit.objects.filter(transaction=transaction_obj)
        self.assertEqual(stored.count(), 3)
        self.assertEqual(response.data["remaining_amount"], Decimal("20.00"))

    def test_create_response_includes_split_names(self):
        alice = self.contacts[0]

        response = self.client.post(
            "/transactions/",
            {
                "payer_user": self.user.id,
                "payer_contact": None,
                "total_amount": "30.00",
                "note": "",
                "transaction_datetime": "2026-01-01T10:00:00Z",
                "splits": [
                    {"user": self.user.id, "contact": None, "amount": "15.00"},
                    {"user": None, "contact": alice.id, "amount": "15.00"},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        names = {
            split["user_name"] or split["contact_name"]
            for split in response.data["splits"]
        }
        self.assertEqual(names, {"owner", alice.name})
        self.assertEqual(response.data["payer_user_name"], "owner")


class ContactBalanceTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user("owner", password="x")
        self.contact = Contact.objects.create(owner=self.user, name="alice")
        self.other_contact = Contact.objects.create(owner=self.user, name="bob")
        self.client.force_authenticate(self.user)
        self.day = 0

    def next_datetime(self):
        self.day += 1
        return timezone.now() - timedelta(days=100 - self.day)

    def user_paid(self, contact, amount, settled):
        transaction_obj = Transaction.objects.create(
            payer_user=self.user,
            total_amount=Decimal(amount) * 2,
            transaction_datetime=self.next_datetime(),
        )
        TransactionSplit.objects.create(
            transaction=transaction_obj,
            user=self.user,
            amount=amount,
            settled_amount=amount,
        )
        return TransactionSplit.objects.create(
            transaction=transaction_obj,
            contact=contact,
            amount=amount,
            settled_amount=settled,
        )

    def contact_paid(self, contact, amount, settled):
        transaction_obj = Transaction.objects.create(
            payer_contact=contact,
            total_amount=Decimal(amount) * 2,
            transaction_datetime=self.next_datetime(),
        )
        TransactionSplit.objects.create(
            transaction=transaction_obj,
            contact=contact,
            amount=amount,
            settled_amount=amount,
        )
        return TransactionSplit.objects.create(
            transaction=transaction_obj,
            user=self.user,
            amount=amount,
            settled_amount=settled,
        )

    def individual(self, contact, direction, amount, settled):
        return IndividualTransaction.objects.create(
            contact=contact,
            direction=direction,
            amount=amount,
            settled_amount=settled,
            transaction_datetime=self.next_datetime(),
        )

    def seed_mixed(self):
        self.user_partial = self.user_paid(self.contact, 30, 10)
        self.contact_full = self.contact_paid(self.contact, 40, 40)
        self.contact_unsettled = self.contact_paid(self.contact, 25, 0)
        self.lend_partial = self.individual(self.contact, "lend", 50, 20)
        self.borrow_unsettled = self.individual(self.contact, "borrow", 10, 0)
        self.borrow_full = self.individual(self.contact, "borrow", 5, 5)

        # Noise that must never affect alice's balance.
        self.user_paid(self.other_contact, 99, 0)
        self.individual(self.other_contact, "lend", 77, 0)

    def get_balance(self, settled):
        response = self.client.get(
            f"/contacts/{self.contact.id}/balance/?settled={settled}"
        )
        self.assertEqual(response.status_code, 200)
        return response.data

    def rows_by_key(self, data):
        return {
            (row["type"], row.get("split_id") or row["individual_transaction_id"]): row
            for row in data["transactions"]
        }

    def test_balance_counts_only_remaining_amounts(self):
        self.seed_mixed()

        # +20 (user paid, 10 of 30 settled)
        # -25 (alice paid, unsettled)
        # +30 (lend, 20 of 50 settled)
        # -10 (borrow, unsettled)
        # fully settled rows contribute nothing
        for settled in ("false", "true"):
            data = self.get_balance(settled)
            self.assertEqual(data["balance"], Decimal("15.00"))
            self.assertEqual(data["contact_name"], "alice")

    def test_unsettled_tab_includes_unsettled_and_partial(self):
        self.seed_mixed()

        rows = self.rows_by_key(self.get_balance("false"))

        self.assertEqual(set(rows), {
            ("expense", self.user_partial.id),
            ("expense", self.contact_unsettled.id),
            ("individual", self.lend_partial.id),
            ("individual", self.borrow_unsettled.id),
        })

        partial = rows[("expense", self.user_partial.id)]
        self.assertEqual(partial["amount"], Decimal("30.00"))
        self.assertEqual(partial["paid_by"], "owner")
        self.assertEqual(partial["settled_amount"], Decimal("10.00"))
        self.assertEqual(partial["remaining_amount"], Decimal("20.00"))
        self.assertFalse(partial["settled"])

        owed = rows[("expense", self.contact_unsettled.id)]
        self.assertEqual(owed["amount"], Decimal("-25.00"))
        self.assertEqual(owed["paid_by"], "alice")

        borrow = rows[("individual", self.borrow_unsettled.id)]
        self.assertEqual(borrow["amount"], Decimal("-10.00"))
        self.assertEqual(borrow["direction"], "borrow")
        self.assertEqual(borrow["paid_by"], "alice")

    def test_settled_tab_includes_partial_and_full(self):
        self.seed_mixed()

        rows = self.rows_by_key(self.get_balance("true"))

        self.assertEqual(set(rows), {
            ("expense", self.user_partial.id),
            ("expense", self.contact_full.id),
            ("individual", self.lend_partial.id),
            ("individual", self.borrow_full.id),
        })

        full = rows[("expense", self.contact_full.id)]
        self.assertTrue(full["settled"])
        self.assertEqual(full["remaining_amount"], Decimal("0.00"))

        lend = rows[("individual", self.lend_partial.id)]
        self.assertEqual(lend["amount"], Decimal("50.00"))
        self.assertEqual(lend["paid_by"], "owner")
        self.assertEqual(lend["remaining_amount"], Decimal("30.00"))
        self.assertFalse(lend["settled"])

    def test_rows_sorted_newest_first(self):
        self.seed_mixed()

        for settled in ("false", "true"):
            dates = [
                row["date"]
                for row in self.get_balance(settled)["transactions"]
            ]
            self.assertEqual(dates, sorted(dates, reverse=True))

    def test_other_users_data_is_excluded(self):
        self.seed_mixed()
        stranger = User.objects.create_user("stranger", password="x")
        stranger_contact = Contact.objects.create(owner=stranger, name="alice")
        IndividualTransaction.objects.create(
            contact=stranger_contact,
            direction="lend",
            amount=500,
            transaction_datetime=timezone.now(),
        )

        self.assertEqual(self.get_balance("false")["balance"], Decimal("15.00"))

    def test_unknown_contact_returns_404(self):
        response = self.client.get("/contacts/999999/balance/?settled=false")

        self.assertEqual(response.status_code, 404)

    def test_other_users_contact_returns_404_without_data(self):
        stranger = User.objects.create_user("stranger", password="x")
        stranger_contact = Contact.objects.create(owner=stranger, name="secret")
        IndividualTransaction.objects.create(
            contact=stranger_contact,
            direction="lend",
            amount=500,
            transaction_datetime=timezone.now(),
        )

        unknown = self.client.get("/contacts/999999/balance/")

        for settled in ("false", "true"):
            response = self.client.get(
                f"/contacts/{stranger_contact.id}/balance/?settled={settled}"
            )

            self.assertEqual(response.status_code, 404)
            # Same response as a missing id, so contact existence isn't leaked.
            self.assertEqual(response.data, unknown.data)
            self.assertNotIn("secret", str(response.content))
            self.assertNotIn("500", str(response.content))

    def settle_all(self, contact):
        return self.client.post(f"/contacts/{contact.id}/settle-all/")

    def test_settle_all_clears_balance(self):
        self.seed_mixed()

        response = self.settle_all(self.contact)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["settled_balance"], Decimal("15.00"))
        self.assertEqual(response.data["splits_settled"], 2)
        self.assertEqual(response.data["individual_settled"], 2)

        data = self.get_balance("false")
        self.assertEqual(data["balance"], 0)
        self.assertEqual(data["transactions"], [])

    def test_settle_all_leaves_other_contacts_alone(self):
        self.seed_mixed()
        bob_balance = self.client.get(
            f"/contacts/{self.other_contact.id}/balance/"
        ).data["balance"]

        self.settle_all(self.contact)

        after = self.client.get(f"/contacts/{self.other_contact.id}/balance/")
        self.assertEqual(after.data["balance"], bob_balance)
        self.assertEqual(len(after.data["transactions"]), 2)

    def test_settle_all_with_nothing_to_settle_returns_400(self):
        self.seed_mixed()
        self.settle_all(self.contact)

        response = self.settle_all(self.contact)

        self.assertEqual(response.status_code, 400)

    def test_settle_all_other_users_contact_returns_404(self):
        stranger = User.objects.create_user("stranger", password="x")
        stranger_contact = Contact.objects.create(owner=stranger, name="secret")
        lend = IndividualTransaction.objects.create(
            contact=stranger_contact,
            direction="lend",
            amount=500,
            transaction_datetime=timezone.now(),
        )

        response = self.settle_all(stranger_contact)

        self.assertEqual(response.status_code, 404)
        lend.refresh_from_db()
        self.assertEqual(lend.settled_amount, 0)

    def test_empty_contact(self):
        data = self.get_balance("false")

        self.assertEqual(data["balance"], 0)
        self.assertEqual(data["transactions"], [])

    def test_query_count_is_constant(self):
        def count(settled):
            with CaptureQueriesContext(connection) as ctx:
                self.get_balance(settled)
            return len(ctx.captured_queries)

        self.user_paid(self.contact, 30, 10)
        self.contact_paid(self.contact, 25, 25)
        self.individual(self.contact, "lend", 50, 20)
        small = {settled: count(settled) for settled in ("false", "true")}

        for i in range(20):
            self.user_paid(self.contact, 30, i % 3 * 10)
            self.contact_paid(self.contact, 25, i % 2 * 25)
            self.individual(self.contact, "borrow", 10, i % 2 * 5)
        large = {settled: count(settled) for settled in ("false", "true")}

        self.assertEqual(small, large)
        self.assertLessEqual(max(large.values()), 3)


    def get_statement(self, **params):
        response = self.client.get(
            f"/contacts/{self.contact.id}/statement/", params
        )
        self.assertEqual(response.status_code, 200)
        return response.data

    def statement_keys(self, data):
        return set(self.rows_by_key(data))

    def test_statement_unsettled_includes_partial_rows(self):
        self.seed_mixed()

        data = self.get_statement(status="unsettled")

        self.assertEqual(self.statement_keys(data), {
            ("expense", self.user_partial.id),
            ("expense", self.contact_unsettled.id),
            ("individual", self.lend_partial.id),
            ("individual", self.borrow_unsettled.id),
        })
        self.assertEqual(data["balance"], Decimal("15.00"))

    def test_statement_settled_only_fully_settled_rows(self):
        self.seed_mixed()

        data = self.get_statement(status="settled")

        self.assertEqual(self.statement_keys(data), {
            ("expense", self.contact_full.id),
            ("individual", self.borrow_full.id),
        })
        self.assertEqual(data["balance"], 0)

    def test_statement_all_defaults_to_every_row(self):
        self.seed_mixed()

        data = self.get_statement(status="all")

        self.assertEqual(len(data["transactions"]), 6)
        self.assertEqual(data["balance"], Decimal("15.00"))

    def test_statement_date_range_is_from_inclusive_to_exclusive(self):
        self.seed_mixed()
        start = self.contact_unsettled.transaction.transaction_datetime
        end = self.borrow_unsettled.transaction_datetime

        data = self.get_statement(
            status="all",
            **{"from": start.isoformat(), "to": end.isoformat()},
        )

        self.assertEqual(self.statement_keys(data), {
            ("expense", self.contact_unsettled.id),
            ("individual", self.lend_partial.id),
        })
        # -25 (alice paid) + 30 (lend remaining)
        self.assertEqual(data["balance"], Decimal("5.00"))

    def test_statement_rejects_bad_params(self):
        url = f"/contacts/{self.contact.id}/statement/"

        self.assertEqual(
            self.client.get(url, {"status": "pending"}).status_code, 400
        )
        self.assertEqual(
            self.client.get(url, {"from": "2026-10-01T00:00"}).status_code, 400
        )
        self.assertEqual(
            self.client.get(url, {"from": "yesterday"}).status_code, 400
        )

    def test_statement_hides_other_users_contacts(self):
        stranger = User.objects.create_user("stranger", password="x")
        foreign = Contact.objects.create(owner=stranger, name="foreign")

        response = self.client.get(f"/contacts/{foreign.id}/statement/")

        self.assertEqual(response.status_code, 404)


class TransactionCreateValidationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user("owner", password="x")
        self.contacts = [
            Contact.objects.create(owner=self.user, name=f"c{i}")
            for i in range(9)
        ]
        stranger = User.objects.create_user("stranger", password="x")
        self.foreign_contact = Contact.objects.create(
            owner=stranger,
            name="foreign"
        )
        self.client.force_authenticate(self.user)

    def payload(self, payer_contact=None, contacts=()):
        splits = [{"user": self.user.id, "contact": None, "amount": "10.00"}]
        splits += [
            {"user": None, "contact": contact.id, "amount": "10.00"}
            for contact in contacts
        ]
        return {
            "payer_user": None if payer_contact else self.user.id,
            "payer_contact": payer_contact.id if payer_contact else None,
            "total_amount": f"{10 * len(splits)}.00",
            "note": "",
            "transaction_datetime": "2026-01-01T10:00:00Z",
            "splits": splits,
        }

    def test_foreign_contact_rejected_as_payer(self):
        response = self.client.post(
            "/transactions/",
            self.payload(
                payer_contact=self.foreign_contact,
                contacts=[self.foreign_contact],
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data,
            {"payer_contact": ["You can only use your own contacts."]},
        )
        self.assertFalse(Transaction.objects.exists())

    def test_foreign_contact_rejected_as_participant(self):
        response = self.client.post(
            "/transactions/",
            self.payload(contacts=[self.contacts[0], self.foreign_contact]),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data,
            {"splits": ["You can only use your own contacts."]},
        )
        self.assertFalse(Transaction.objects.exists())

    def test_own_contact_payer_accepted(self):
        response = self.client.post(
            "/transactions/",
            self.payload(
                payer_contact=self.contacts[0],
                contacts=[self.contacts[0]],
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["payer_contact_name"], "c0")

    def test_query_count_grows_by_one_per_participant(self):
        def count(contacts):
            with CaptureQueriesContext(connection) as ctx:
                response = self.client.post(
                    "/transactions/",
                    self.payload(contacts=contacts),
                    format="json",
                )
            self.assertEqual(response.status_code, 201)
            return len(ctx.captured_queries)

        two = count(self.contacts[:1])
        ten = count(self.contacts[:9])

        # Each extra participant costs only its own primary-key lookup.
        self.assertEqual(ten - two, 8)


class IndividualTransactionValidationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user("owner", password="x")
        self.contact = Contact.objects.create(owner=self.user, name="alice")
        stranger = User.objects.create_user("stranger", password="x")
        self.foreign_contact = Contact.objects.create(
            owner=stranger,
            name="foreign"
        )
        self.client.force_authenticate(self.user)
        self.data = {
            "direction": "lend",
            "amount": "25.00",
            "note": "",
            "transaction_datetime": "2026-01-01T10:00:00Z",
        }

    def serializer_for(self, contact):
        request = APIRequestFactory().post("/")
        request.user = self.user
        return IndividualTransactionSerializer(
            data=self.data,
            context={"request": request, "contact": contact},
        )

    def test_foreign_contact_rejected_by_api(self):
        response = self.client.post(
            f"/contacts/{self.foreign_contact.id}/individual-transactions/",
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data, {"error": "Contact not found."})
        self.assertFalse(IndividualTransaction.objects.exists())

    def test_foreign_contact_rejected_by_serializer(self):
        serializer = self.serializer_for(self.foreign_contact)

        self.assertFalse(serializer.is_valid())
        self.assertEqual(
            serializer.errors,
            {"contact": ["You can only use your own contacts."]},
        )

    def test_own_contact_validates_without_queries(self):
        contact = Contact.objects.get(id=self.contact.id)
        serializer = self.serializer_for(contact)

        with self.assertNumQueries(0):
            self.assertTrue(serializer.is_valid())

    def test_own_contact_created_by_api(self):
        response = self.client.post(
            f"/contacts/{self.contact.id}/individual-transactions/",
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["contact_name"], "alice")


class ProfileBalanceTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user("owner", password="x")
        self.alice = Contact.objects.create(owner=self.user, name="alice")
        self.bob = Contact.objects.create(owner=self.user, name="bob")
        self.carol = Contact.objects.create(owner=self.user, name="carol")
        self.client.force_authenticate(self.user)

    def individual(self, contact, direction, amount, settled=0):
        return IndividualTransaction.objects.create(
            contact=contact,
            direction=direction,
            amount=amount,
            settled_amount=settled,
            transaction_datetime=timezone.now(),
        )

    def split_paid_by_contact(self, contact, amount, settled=0):
        transaction_obj = Transaction.objects.create(
            payer_contact=contact,
            total_amount=amount,
            transaction_datetime=timezone.now(),
        )
        return TransactionSplit.objects.create(
            transaction=transaction_obj,
            user=self.user,
            amount=amount,
            settled_amount=settled,
        )

    def get_profile(self):
        response = self.client.get("/profile/balance/")
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_contacts_are_net_and_sorted_by_size(self):
        # alice: lent 1000, she paid 300 for the user -> owes 700.
        self.individual(self.alice, "lend", 1000)
        self.split_paid_by_contact(self.alice, 300)
        # bob: borrowed 900, 100 of it repaid -> user owes 800.
        self.individual(self.bob, "borrow", 900, settled=100)

        data = self.get_profile()

        self.assertEqual(
            [(c["name"], c["balance"], c["open_count"]) for c in data["contacts"]],
            [("bob", Decimal("-800"), 1), ("alice", Decimal("700"), 2)],
        )
        self.assertEqual(data["lend"], Decimal("700"))
        self.assertEqual(data["borrow"], Decimal("800"))
        self.assertEqual(data["profile_balance"], Decimal("-100"))

    def test_settled_and_cancelled_out_contacts_are_excluded(self):
        self.individual(self.alice, "lend", 50, settled=50)
        self.individual(self.bob, "lend", 40)
        self.individual(self.bob, "borrow", 40)

        data = self.get_profile()

        self.assertEqual(data["contacts"], [])
        self.assertEqual(data["lend"], 0)
        self.assertEqual(data["borrow"], 0)

    def test_other_users_contacts_are_excluded(self):
        other = User.objects.create_user("other", password="x")
        stranger = Contact.objects.create(owner=other, name="stranger")
        self.individual(stranger, "lend", 500)
        self.individual(self.carol, "lend", 20)

        data = self.get_profile()

        self.assertEqual([c["name"] for c in data["contacts"]], ["carol"])

    def test_query_count_is_constant(self):
        for contact in (self.alice, self.bob, self.carol):
            self.individual(contact, "lend", 10)
            self.split_paid_by_contact(contact, 5)

        with CaptureQueriesContext(connection) as queries:
            self.get_profile()

        self.assertLessEqual(len(queries), 3)


class DataIntegrityRegressionTests(APITestCase):
    """
    Each test pins a bug where bad input either crashed (500) or
    saved splits that no longer add up to the transaction total.
    """

    def setUp(self):
        self.user = User.objects.create_user("owner", password="pw")
        self.client.force_authenticate(self.user)
        self.alice = Contact.objects.create(owner=self.user, name="Alice")
        self.when = timezone.now().isoformat()

    def create(self, splits, total="100", payer_user=True):
        return self.client.post("/transactions/", {
            "payer_user": self.user.id if payer_user else None,
            "payer_contact": None if payer_user else self.alice.id,
            "total_amount": total,
            "note": "",
            "transaction_datetime": self.when,
            "splits": splits,
        }, format="json")

    def me(self, amount):
        return {"user": self.user.id, "contact": None, "amount": amount}

    def alice_split(self, amount):
        return {"user": None, "contact": self.alice.id, "amount": amount}

    def assert_splits_match_total(self, transaction_id):
        transaction = Transaction.objects.get(id=transaction_id)
        split_total = sum(s.amount for s in transaction.splits.all())
        self.assertEqual(split_total, transaction.total_amount)

    def test_delete_contact_with_individual_transaction_returns_400(self):
        IndividualTransaction.objects.create(
            contact=self.alice, direction="lend",
            amount=Decimal("10"), transaction_datetime=timezone.now(),
        )
        response = self.client.delete(f"/contacts/{self.alice.id}/")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Contact.objects.filter(id=self.alice.id).exists())

    def test_settle_with_non_numeric_amount_returns_400(self):
        tx = self.create([self.me("50"), self.alice_split("50")]).json()
        split_id = next(s["id"] for s in tx["splits"] if s["contact"])
        individual = IndividualTransaction.objects.create(
            contact=self.alice, direction="lend",
            amount=Decimal("10"), transaction_datetime=timezone.now(),
        )
        for bad in ("abc", "NaN", "Infinity"):
            r1 = self.client.post(
                f"/transaction-splits/{split_id}/settle/",
                {"amount": bad}, format="json",
            )
            r2 = self.client.post(
                f"/individual-transactions/{individual.id}/settle/",
                {"amount": bad}, format="json",
            )
            self.assertEqual(r1.status_code, 400, bad)
            self.assertEqual(r2.status_code, 400, bad)

    def test_negative_split_and_non_positive_total_rejected(self):
        response = self.create([self.me("150"), self.alice_split("-50")])
        self.assertEqual(response.status_code, 400)
        response = self.create([self.me("0"), self.alice_split("0")], total="0")
        self.assertEqual(response.status_code, 400)

    def test_payer_may_have_zero_share(self):
        response = self.create([self.me("0"), self.alice_split("100")])
        self.assertEqual(response.status_code, 201)

    def test_settled_participant_amount_cannot_change(self):
        tx = self.create([self.me("50"), self.alice_split("50")]).json()
        split_id = next(s["id"] for s in tx["splits"] if s["contact"])
        self.client.post(
            f"/transaction-splits/{split_id}/settle/",
            {"amount": "20"}, format="json",
        )
        response = self.client.patch(f"/transactions/{tx['id']}/", {
            "splits": [self.me("70"), self.alice_split("30")],
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assert_splits_match_total(tx["id"])

    def test_old_payer_removed_on_payer_change(self):
        tx = self.create([self.me("50"), self.alice_split("50")]).json()
        response = self.client.patch(f"/transactions/{tx['id']}/", {
            "payer_user": None,
            "payer_contact": self.alice.id,
            "splits": [self.alice_split("100")],
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["splits"]), 1)
        self.assert_splits_match_total(tx["id"])
