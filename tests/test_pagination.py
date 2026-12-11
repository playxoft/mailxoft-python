from urllib.parse import parse_qs, urlsplit

from .helpers import MailxoftTestCase, answer


def query(call):
    return {name: values[0] for name, values in parse_qs(urlsplit(call.url).query).items()}


class PaginationTest(MailxoftTestCase):
    def test_list_returns_one_page(self):
        page = {"data": [{"id": "con_2"}, {"id": "con_1"}], "next_cursor": "con_1"}
        api = self.answers(answer(200, page))
        self.assertEqual(self.client().contacts.list(limit=2, audience_id="aud_1"), page)
        self.assertEqual(query(api.calls[0]), {"limit": "2", "audience_id": "aud_1"})

    def test_list_all_walks_every_page_with_the_same_filters(self):
        api = self.answers(
            answer(200, {"data": [{"id": "em_3"}, {"id": "em_2"}], "next_cursor": "em_2"}),
            answer(200, {"data": [{"id": "em_1"}], "next_cursor": None}),
        )
        ids = [email["id"] for email in self.client().emails.list_all(status="bounced", limit=2)]
        self.assertEqual(ids, ["em_3", "em_2", "em_1"])
        self.assertEqual(query(api.calls[0]), {"status": "bounced", "limit": "2"})
        self.assertEqual(query(api.calls[1]), {"status": "bounced", "limit": "2", "cursor": "em_2"})

    def test_list_all_starts_at_the_given_cursor(self):
        api = self.answers(answer(200, {"data": [], "next_cursor": None}))
        self.assertEqual(list(self.client().domains.list_all({"cursor": "dom_9"})), [])
        self.assertEqual(query(api.calls[0]), {"cursor": "dom_9"})

    def test_list_all_fetches_the_next_page_only_when_needed(self):
        api = self.answers(answer(200, {"data": [{"id": "sup_2"}, {"id": "sup_1"}], "next_cursor": "sup_1"}))
        first = next(iter(self.client().suppressions.list_all()))
        self.assertEqual(first, {"id": "sup_2"})
        self.assertEqual(len(api.calls), 1)

    def test_list_all_makes_no_call_until_it_is_iterated(self):
        api = self.answers()
        self.client().templates.list_all()
        self.assertEqual(api.calls, [])
