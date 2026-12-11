"""Local FAQ retrieval baseline; not the team's trained ML classifier.

Uses only the supplied FAQ answers and training paraphrases. No external calls,
student-account access, or storage of messages. Replace with model inference
when the team integration is ready.
"""
import csv
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'processed'
ADVISOR = 'https://studentsuccess.conestogac.on.ca/'
STOP = set('a an the i me my we our you your can could would should do does did how what where when is are am be to for of in on at it this that and or with as have has please about find get'.split())
ALIASES = {'paying': 'pay', 'payment': 'pay', 'payments': 'pay', 'paid': 'pay', 'fees': 'fee', 'scholarships': 'award', 'scholarship': 'award', 'awards': 'award', 'bursaries': 'award', 'applying': 'apply', 'application': 'apply', 'documents': 'document', 'courses': 'course', 'deadlines': 'deadline'}


def normalise(text):
    text = unicodedata.normalize('NFKC', text).lower().replace('’', "'")
    return ' '.join(re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text))


def tokens(text):
    return [ALIASES.get(t, t) for t in normalise(text).split() if t not in STOP]


class FAQService:
    def __init__(self, data_dir=DATA):
        with (data_dir / 'faq_kb.csv').open(newline='', encoding='utf-8-sig') as f:
            self.faqs = {row['faq_id']: row for row in csv.DictReader(f)}
        examples = [(key, row['question']) for key, row in self.faqs.items()]
        with (data_dir / 'intent_train.csv').open(newline='', encoding='utf-8-sig') as f:
            examples += [(row['faq_id'], row['text']) for row in csv.DictReader(f) if row['faq_id'] in self.faqs]
        self.examples = list(dict.fromkeys(examples))
        documents = [tokens(text) for _, text in self.examples]
        counts = Counter(t for doc in documents for t in set(doc))
        self.idf = {t: math.log((len(documents) + 1) / (n + 1)) + 1 for t, n in counts.items()}
        self.vectors = [self.vector(doc) for doc in documents]
        self.keywords = [normalise(line) for line in (data_dir / 'distress_keywords.txt').read_text().splitlines() if line.strip() and not line.lstrip().startswith('#')]

    def vector(self, words):
        weights = {t: (1 + math.log(n)) * self.idf.get(t, 1) for t, n in Counter(words).items()}
        norm = math.sqrt(sum(w*w for w in weights.values())) or 1
        return {t: w/norm for t, w in weights.items()}

    def answer(self, message):
        text = normalise(message)
        result = {'reply': '', 'sources': [], 'escalate': False, 'mode': 'local_faq'}
        # Phrase boundaries avoid matching a distress keyword inside another word.
        if any(' '+phrase+' ' in ' '+text+' ' for phrase in self.keywords):
            return dict(result, escalate=True, advisor_url=ADVISOR,
                        reply='Thank you for reaching out. You deserve support. A Student Success Advisor can help you work through your next step.')
        if text in {'hi', 'hello', 'hey', 'good morning', 'good afternoon'}:
            return dict(result, reply='Hello! I can help with tuition payments, OSAP, scholarships, refunds, and student services. What would you like to know?')
        if text in {'thanks', 'thank you', 'thank you very much'}:
            return dict(result, reply='You’re welcome! Let me know if you have another student affairs question.')
        if any(word in text.split() for word in ('advisor', 'counsellor', 'counselor')):
            return dict(result, escalate=True, advisor_url=ADVISOR, reply='A Student Success Advisor can help. Use the advisor button to find support.')
        words = tokens(message)
        query = self.vector(words)
        ranked = sorted(((sum(w * vector.get(t, 0) for t, w in query.items()), faq_id, example)
                         for (faq_id, example), vector in zip(self.examples, self.vectors)), reverse=True)
        score, faq_id, example = ranked[0]
        overlap = len(set(words) & set(tokens(example)))
        coverage = overlap / max(1, len(set(words)))
        # Unknown queries receive an honest fallback rather than an unrelated answer.
        if score < .42 or coverage < .45 or (overlap < 2 and text != normalise(example) and set(words) not in ({'award'}, {'refund'}, {'msfaa'}, {'timetable'})):
            return dict(result, reply='I couldn’t confidently match that question to the project’s FAQ knowledge base. Try asking specifically about tuition payments, OSAP, scholarships, refunds, or portal access. For personal circumstances or anything outside these FAQs, use Talk to an advisor.')
        row = self.faqs[faq_id]
        return dict(result, reply=row['answer'], faq_id=faq_id, sources=[{
            'title': row['source_document'], 'page': row['source_page'], 'url': row['source_url']
        }])
