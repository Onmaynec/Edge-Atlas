import copy
import hashlib
import unittest

from edgeatlas.model import ROOT,canonical,load_cases,validate_cases
from edgeatlas.adapters import select_cases,check_case
from edgeatlas.reference import evaluate
from edgeatlas.database_protocols import sql_result,http_message,percent_decode,http_uri,chunked_body


class DatabaseProtocolTests(unittest.TestCase):
    def test_legacy_digest(self):
        old=sorted((c for c in load_cases() if c["introduced_in"] in {"0.1.0","0.2.0","0.3.0"}),key=lambda c:c["id"])
        self.assertEqual(len(old),4779)
        digest=hashlib.sha256("".join(canonical(c)+"\n" for c in old).encode("ascii")).hexdigest()
        self.assertEqual(digest,(ROOT/"tests/v0.3.0-records.sha256").read_text().strip())

    def test_sql_null_and_constraints(self):
        self.assertEqual(sql_result("compare",[None,None])["value"],[[None,1,None]])
        self.assertEqual(sql_result("unique",[None,None])["value"],[[2]])
        self.assertEqual(sql_result("unique",[1,1])["value"],"constraint")
        self.assertEqual(sql_result("foreign_key",[1,2])["value"],"constraint")
        self.assertEqual(sql_result("transaction",[1,2,"rollback"])["value"],[[1,1]])

    def test_sql_values_are_not_executable(self):
        value="'); DROP TABLE t; --"
        self.assertEqual(sql_result("unique",[value,1])["value"],[[2]])
        with self.assertRaises(ValueError):
            sql_result("transaction",[1,2,"DROP TABLE t"])
        with self.assertRaises(ValueError):
            sql_result("SELECT 1",[])

    def test_http_length_and_ambiguity(self):
        head=b"POST / HTTP/1.1\r\nHost: example.test\r\n"
        self.assertEqual(http_message(head+b"Content-Length: 1\r\n\r\nx",True)["value"]["body_bytes"],1)
        for fields in (b"Content-Length: 1\r\ncontent-length: 1\r\n",b"Transfer-Encoding: chunked\r\n",b"Content-Length: 2\r\n"):
            self.assertEqual(http_message(head+fields+b"\r\nx",True)["value"],"invalid_message")

    def test_percent_and_uri(self):
        self.assertEqual(percent_decode("%2520")["value"],"253230")
        self.assertEqual(percent_decode("😀")["value"],"invalid_percent")
        self.assertTrue(http_uri("https://example.test/a%20b"))
        self.assertFalse(http_uri("https://127.1/"))
        self.assertFalse(http_uri("https://user@example.test/"))

    def test_chunked_and_affinity(self):
        self.assertEqual(chunked_body(b"1\r\na\r\n2\r\nbc\r\n0\r\n\r\n")["value"],"616263")
        self.assertEqual(chunked_body(b"0\r\nX: y\r\n\r\n")["value"],"invalid_message")
        self.assertEqual(sql_result("affinity",["001"])["value"],[["integer","1","text","001","text","001"]])

    def test_adapter(self):
        selected=select_cases(category="DB",operation="sql.compare",version="0.4.0")
        self.assertEqual(len(selected),784)
        check_case(selected[0],evaluate)
        with self.assertRaises(AssertionError):
            check_case(selected[0],lambda _ : {"kind":"sql_rows","value":[[0,0,0]]})

    def test_new_binary_facts(self):
        c=copy.deepcopy(next(c for c in load_cases() if c["operation"]=="net.http1_request"))
        self.assertEqual(validate_cases([c]),[])
        c["byte_facts"]["input"]["length"]+=1
        self.assertTrue(validate_cases([c],execute=False))
