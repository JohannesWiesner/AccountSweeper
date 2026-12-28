"""Synthetic tests for matching, CSV safety and database downloads."""
import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from enrich_with_jdm import (
    GROUP_HEADER, ORIGINAL_HEADER, JDM_FIELDS, MANUAL_FIELDS, JDM_COLUMN_ORDER,
    JDM_DATABASE_URL, dataset, ensure_database, is_official_url, match_row,
    payload, prepare, read_csv, safe_url,
)
from utils import ordered_columns, safe_cell, write_csv

class JDMTests(unittest.TestCase):
    def test_matching_csv_and_downloads(self):
        with TemporaryDirectory() as td:
            p = Path(td)
            db = p/"jdm.json"
            sample = [
                {"name":"Example", "domains":["example.com"], "url":"https://example.com/delete",
                 "url_de":"https://example.com/de/loeschen","difficulty":"easy",
                 "notes":"English","notes_de":"Anleitung; mit Komma, und\nZeilenumbruch"},
                {"name":"Special service", "domains":["account.example.com"],"difficulty":"hard",
                 "url":"https://account.example.com/contact","email":"privacy@example.com"},
                {"name":"Regional A","domains":["regional.example"],"difficulty":"easy","url":"https://regional.example/a"},
                {"name":"Regional B","domains":["regional.example"],"difficulty":"limited","url":"https://regional.example/b"},
                {"name":"Delivery service","domains":["gmail.com"],"url":"https://gmail.com/delete","difficulty":"easy"},
                {"name":"Security test","domains":["bad.example"],"url":"javascript:alert(1)","notes":"=1+1","difficulty":"hard"},
                {"name":"Guest","domains":["co.uk"]},
                {"name":"Other","domains":["example.co.uk"]},
                {"name":"International domain","domains":["bücher.example"]},
            ]
            db.write_text(json.dumps(sample,ensure_ascii=False),encoding="utf-8")
            idx,records,skip,digest,date=dataset(db)
            self.assertEqual(skip, 1)
            def match(d,orig=""):
                """Match a fictional domain against the test dataset."""
                return match_row({"Domain Group / Sender Domain":d,ORIGINAL_HEADER:orig},idx,records,digest,date)
            self.assertEqual(match('example.com')['JDM Service (Suggested)'], 'Example')
            self.assertEqual(match('mail.example.com')['JDM Match Type'], 'Subdomain match')
            self.assertEqual(match('mail.example.com')['JDM Deletion URL'], 'https://example.com/delete')
            self.assertEqual(payload(sample[0], preferred_language='de')[0], 'https://example.com/de/loeschen')
            self.assertEqual(payload(sample[0], preferred_language='de')[2], 'de')
            self.assertEqual(match('account.example.com')['JDM Service (Suggested)'], 'Special service')
            self.assertEqual(match('example.com', 'mail.example.com | account.example.com')['JDM Match'], 'Ambiguous — review')
            self.assertFalse(match('regional.example')['JDM Deletion URL'])
            self.assertEqual(match('regional.example')['JDM Match'], 'Ambiguous — review')
            self.assertEqual(match('notexample.com')['JDM Match'], 'No match')
            self.assertEqual(match('mail.notexample.com')['JDM Match'], 'No match')
            self.assertEqual(match('some.co.uk')['JDM Match'], 'No match')
            self.assertEqual(match('gmail.com')['JDM Match'], 'Shared domain — review')
            self.assertEqual(match('example.com', 'mail.example.com | unknown.example')['JDM Match'], 'Partial match — review')
            self.assertEqual(match('bad.example')['JDM Deletion URL'], '')
            self.assertEqual(match('bücher.example')['JDM Service (Suggested)'], 'International domain')
            self.assertEqual(safe_cell('=1+1'), "'=1+1")
            self.assertEqual(safe_url('https://example.com@evil.example/a'), '')
            self.assertEqual(safe_url('https://example.com\\evil.example/a'), '')
            self.assertEqual(safe_url('https://example.com:invalid/a'), '')
            # Test current CSV domain columns, delimiters, original data and manual notes.
            for n,domain_header in enumerate((GROUP_HEADER, ORIGINAL_HEADER, GROUP_HEADER)):
                src=p/f"input{n}.csv"
                sep=(";", ",", "\t")[n]
                heads=[domain_header,"Score","Notes","Decision","Deletion Requested On"]
                data=[["example.com","85","My; note\nsecond line","Keep","2026-01-02"],
                      ["bad.example","25","= Existing entry","Delete",""]]
                with src.open("w",encoding="utf-8-sig",newline="") as f:
                    w=csv.writer(f,delimiter=sep); w.writerow(heads); w.writerows(data)
                before=src.read_bytes()
                h,rows,delimiter,stats=prepare(src,idx,records,digest,date,output_columns=None,exclude_columns=[])
                self.assertTrue(h == ordered_columns(heads + JDM_FIELDS + [x for x in MANUAL_FIELDS if x not in heads], JDM_COLUMN_ORDER) and delimiter == sep)
                self.assertTrue(rows[0]['Notes'] == data[0][2] and rows[0]['Decision'] == 'Keep')
                self.assertEqual(rows[0]['Deletion Requested On'], '2026-01-02')
                self.assertEqual(rows[1]['JDM Deletion Instructions'], "'=1+1")
                target=p/f"output{n}.csv"
                write_csv(target,h,rows,sep)
                self.assertEqual(src.read_bytes(), before)
                self.assertEqual(stats['Match'], 2)
                try:
                    write_csv(target,h,rows,sep)
                    raise AssertionError("Overwriting was possible")
                except FileExistsError:
                    pass
                try:
                    prepare(target,idx,records,digest,date)
                    raise AssertionError("Existing JDM columns accepted without opt-in")
                except ValueError:
                    pass
                hh,rr,_,_=prepare(target,idx,records,digest,date,refresh=True,output_columns=None,exclude_columns=[])
                self.assertTrue(hh == h and rr[0]['Notes'] == data[0][2] and (rr[0]['Deletion Requested On'] == '2026-01-02'))
                ordered, custom, _, _ = prepare(src,idx,records,digest,date,column_order=["JDM Deletion URL","Notes","Not present"],output_columns=None,exclude_columns=[])
                self.assertEqual(ordered[:2], ['JDM Deletion URL', 'Notes'])
                self.assertEqual(set(ordered), set(h))
                self.assertEqual(custom, rows)
                selected, subset_rows, _, _ = prepare(src,idx,records,digest,date,output_columns=["JDM Deletion URL","Notes"],exclude_columns=[])
                self.assertEqual(selected, ['JDM Deletion URL', 'Notes'])
                subset_file=p/f"subset{n}.csv"
                write_csv(subset_file,selected,subset_rows,sep)
                with subset_file.open(encoding="utf-8-sig",newline="") as f:
                    r=csv.DictReader(f,delimiter=sep)
                    self.assertTrue(r.fieldnames == selected and next(r)['Notes'] == data[0][2])
                excluded, _, _, _ = prepare(src,idx,records,digest,date,output_columns=None,exclude_columns=["Score","JDM Note"])
                self.assertEqual(set(excluded), set(h) - {'Score', 'JDM Note'})
                self.assertEqual(src.read_bytes(), before)
            # Offline download tests: existing, missing and invalid files, and offline mode.
            download_target=p/"missing"/"jdm.json"
            calls=[]
            def fake_download():
                """Simulate the download and count calls."""
                calls.append(1)
                return db.read_bytes()
            self.assertTrue(ensure_database(download_target, downloader=fake_download, auto_download=True))
            self.assertTrue(download_target.read_bytes() == db.read_bytes() and len(calls) == 1)
            self.assertFalse(ensure_database(download_target, downloader=fake_download, auto_download=True))
            self.assertFalse(ensure_database(download_target, offline=True, downloader=fake_download))
            self.assertEqual(len(calls), 1)
            for kwargs in ({"offline":True,"auto_download":True},{"auto_download":False}):
                try:
                    ensure_database(p/"offline.json",downloader=fake_download,**kwargs)
                    raise AssertionError("Download occurred despite being disabled")
                except ValueError:
                    pass
            self.assertEqual(len(calls), 1)
            self.assertFalse((p / 'offline.json').exists())
            try:
                ensure_database(p/"invalid.json",downloader=lambda:b"<html>Error</html>",auto_download=True)
                raise AssertionError("Invalid JSON file was saved")
            except ValueError:
                pass
            self.assertFalse((p / 'invalid.json').exists())
            self.assertTrue(is_official_url(JDM_DATABASE_URL))
            self.assertFalse(is_official_url('https://evil.example/jdm-contrib/jdm/master/_data/sites.json'))
            self.assertFalse(is_official_url('http://raw.githubusercontent.com/jdm-contrib/jdm/master/_data/sites.json'))


    def test_reject_malformed_csv_records(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            for body in ("example.com", "example.com;note;extra"):
                with self.subTest(body=body):
                    path.write_text(f"{GROUP_HEADER};Notes\n{body}\n", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "Invalid column count"):
                        read_csv(path)

    def test_equivalent_jdm_variants(self):
        from enrich_with_jdm import build_index

        entries = [
            {"name": "Example", "domains": ["example.com"], "url": "https://example.com/delete"},
            {"name": "example", "domains": ["mail.example.com"], "url": "https://example.com/delete"},
        ]
        index, records, _ = build_index(json.dumps(entries).encode("utf-8"))
        row = {ORIGINAL_HEADER: "example.com | mail.example.com"}
        result = match_row(row, index, records, "digest", "date")
        self.assertEqual(result["JDM Match"], "Match")
        self.assertEqual(result["JDM Service (Suggested)"], "Example")
        self.assertEqual(result["JDM Deletion URL"], "https://example.com/delete")
