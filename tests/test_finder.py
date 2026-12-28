"""Synthetic tests for multilingual recognition and mailbox exports."""
import csv
import mailbox
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path

from find_accounts import (
    FINDER_FIELDS, LABELS, SEARCH_PATTERNS, analyze, csv_rows, detect,
    domain_group, read_labels, score, status, write_csv,
)

class FinderTests(unittest.TestCase):
    def test_multilingual_patterns_and_grouping(self):
        examples = {
            "DE":"Dein Konto wurde erstellt","EN":"Your account has been created",
            "FR":"Votre compte a été créé","ES":"Tu cuenta ha sido creada",
            "IT":"Il tuo account è stato creato","PT":"A sua conta foi criada",
            "NL":"Je account is aangemaakt","PL":"Twoje konto zostało utworzone",
            "TR":"Hesabınız oluşturuldu","SV":"Ditt konto har skapats","JA":"アカウントが作成されました"}
        for lang,subject in examples.items():
            ev,ls,hits=detect(subject,"")
            self.assertTrue('Registration completed' in hits and lang in ls, (lang, ev, ls))
        # At least one typical phrase per category and language.
        for lang,categories in SEARCH_PATTERNS.items():
            for cat,phrases in categories.items():
                if not phrases:
                    continue
                example=phrases[0]
                ev,ls,hits=detect(example,"")
                self.assertIn(cat, hits, (lang, cat, example, ev))
        self.assertLessEqual(detect('Newsletter', 'Your account has been created')[0]['Registration completed'], 20)
        self.assertEqual(domain_group('mail.example.com'), 'example.com')
        self.assertEqual(domain_group('news.example.co.uk'), 'example.co.uk')
        self.assertEqual(domain_group('mail.tenant.github.io'), 'mail.tenant.github.io')
        self.assertEqual(domain_group('other.example.com'), 'other.example.com')
        self.assertLessEqual(detect('Guest checkout order confirmation', '')[0]['Order/invoice'], 10)
        self.assertNotIn('Account closure reported', detect('Account deletion requested', '')[0])

    def test_aggregation_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            files=[p/"INBOX",p/"All Mail"]
            data=[
                ("accounts@example.com","Your account has been created","1","",False),
                ("security.example@example.com","New login","2","",False),
                ("robot@mail.example.com","Reset your password","3","",False),
                ("robot@mail.example.com","Your account has been deleted","4","",False),
                ("robot@guest.example","Guest checkout order confirmation","5","",False),
                ("robot@news.example","Newsletter","6","Verify your email",True),
                ("robot@foreign.example","アカウントが作成されました","7","",False),
                ("robot@request.example","Account deletion requested","8","",False),
            ]
            for n,file in enumerate(files):
                b=mailbox.mbox(file)
                for sender,subject,mid,body,marketing in (data if n==0 else data[:2]):
                    m=EmailMessage()
                    m["From"]=sender; m["Subject"]=subject; m["Message-ID"]=f"<{mid}@test.example>"
                    m["Date"]="Wed, "+("25" if mid=="4" else "18")+" Dec 2024 12:00:00 +0000"
                    if marketing: m["List-Unsubscribe"]="<mailto:unsubscribe@example.com>"
                    m.set_content(body)
                    b.add(m)
                b.close()
            mapping = p/"services.csv"
            mapping.write_text("Domain;Service\nexample.com;Example Service\n", encoding="utf-8")
            self.assertEqual(read_labels(mapping)['example.com'], 'Example Service')
            originals=[f.read_bytes() for f in files]
            groups,raw,stats=analyze(files)
            self.assertTrue(stats['duplicates'] == 2 and stats['analysed'] == 8 and (not stats['read_errors']), stats)
            self.assertTrue(groups['example.com']['n'] == 4 and score(groups['example.com']) == 95)
            self.assertTrue(status(groups['example.com']).startswith('Account closure reported'))
            self.assertEqual(groups['example.com']['kat']['Password reset'], 1)
            self.assertLess(score(groups['news.example']), 25)
            self.assertLess(score(groups['guest.example']), 25)
            self.assertTrue(status(groups['request.example']).startswith('Deletion request'))
            self.assertEqual([f.read_bytes() for f in files], originals)
            write_csv(p/"test.csv",csv_rows(groups,25,LABELS,output_columns=None,exclude_columns=[]))
            with (p/"test.csv").open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter=";"))
            self.assertEqual(len(rows), 3, rows)
            self.assertEqual(rows[0]['Original Sender Domains'], 'example.com | mail.example.com')
            # Change the order without losing values or columns.
            custom = list(csv_rows(groups,25,LABELS,["Score","Notes"],output_columns=None,exclude_columns=[]))
            self.assertEqual(custom[0][:2], ['Score', 'Notes'])
            self.assertEqual(set(custom[0]), set(FINDER_FIELDS))
            self.assertEqual(dict(zip(custom[0], custom[1]))['Original Sender Domains'], rows[0]['Original Sender Domains'])
            self.assertEqual(str(dict(zip(custom[0], custom[1]))['Score']), rows[0]['Score'])
            selected = list(csv_rows(groups,25,LABELS,output_columns=["Score","Service (Suggested)"],exclude_columns=[]))
            self.assertTrue(selected[0] == ['Score', 'Service (Suggested)'] and selected[1][0] == 95)
            excluded = list(csv_rows(groups,25,LABELS,output_columns=None,exclude_columns=["Notes","Score"]))
            self.assertEqual(set(excluded[0]), set(FINDER_FIELDS) - {'Notes', 'Score'})
            # A written CSV contains only the selected columns.
            write_csv(p/"selected.csv",iter(selected))
            with (p/"selected.csv").open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(next(csv.reader(f, delimiter=';')), selected[0])
            for invalid_selection in ([],["Unknown column"],["Score","Score"]):
                try:
                    list(csv_rows(groups,25,LABELS,output_columns=invalid_selection,exclude_columns=[]))
                    raise AssertionError("Invalid column selection accepted")
                except ValueError:
                    pass
            for invalid in (["Score","Score"],["Unknown column"]):
                try:
                    list(csv_rows(groups,25,LABELS,invalid,output_columns=None,exclude_columns=[]))
                    raise AssertionError("Invalid column order accepted")
                except ValueError:
                    pass
