import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from preview_ui import PreviewHandler
from src.faq_service import FAQService


class FAQTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = FAQService()
        class QuietHandler(PreviewHandler):
            service = cls.service
            def log_message(self, *args): pass
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = 'http://127.0.0.1:' + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self, payload, path='/chat', content_type='application/json'):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        req = Request(self.base + path, data=body, headers={'Content-Type': content_type})
        try: response = urlopen(req)
        except HTTPError as error: response = error
        with response: return response.status, json.load(response)

    def test_suggested_questions_return_real_faqs(self):
        for question, faq in [('How can I pay my tuition fees?', 'FAQ001'), ('How do I apply for OSAP?', 'FAQ007'), ('Where can I find scholarships and awards?', 'FAQ015')]:
            with self.subTest(question=question):
                status, response = self.post({'message': question})
                self.assertEqual(status, 200)
                self.assertEqual(response['faq_id'], faq)
                self.assertEqual(response['reply'], self.service.faqs[faq]['answer'])
                self.assertTrue(response['sources'])

    def test_unknown_question_does_not_invent_answer(self):
        response = self.service.answer('What is the weather tomorrow?')
        self.assertEqual(response['sources'], [])
        self.assertNotIn('faq_id', response)

    def test_distress_takes_priority_over_tuition(self):
        response = self.service.answer('I feel hopeless, how can I pay my tuition fees?')
        self.assertTrue(response['escalate'])
        self.assertEqual(response['sources'], [])

    def test_invalid_input(self):
        for payload in ({}, [], {'message': None}, {'message': ' '}, {'message': 'a'*2001}, b'{invalid'):
            with self.subTest(payload=str(payload)[:40]):
                self.assertEqual(self.post(payload)[0], 400)

    def test_protocol_errors(self):
        self.assertEqual(self.post({'message': 'hello'}, '/missing')[0], 404)
        self.assertEqual(self.post(b'hello', content_type='text/plain')[0], 415)
        self.assertEqual(self.post(b'x'*16385)[0], 413)

    def test_health_and_static_page(self):
        with urlopen(self.base + '/health') as response:
            self.assertEqual(json.load(response)['mode'], 'local_faq')
        with urlopen(self.base + '/') as response:
            self.assertIn(b'Student AI Support', response.read())

    def test_greeting(self):
        self.assertIn('Hello', self.post({'message': 'hello'})[1]['reply'])

if __name__ == '__main__': unittest.main()
