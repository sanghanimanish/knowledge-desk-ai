import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import create_app
from app.retrieval import chunk_text, retrieve
from app.provider import ProviderUnavailable

class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/"test.db"
        self.client=TestClient(create_app(self.db))
        self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
    def add(self):
        r=self.client.post("/api/documents",json={"title":"Returns Policy","text":"Returns are accepted within 14 days of delivery with proof of purchase. Refunds take seven business days."})
        self.assertEqual(r.status_code,201)
        return r.json()["id"]
    def test_home(self):
        self.assertIn("KnowledgeDesk",self.client.get("/").text)
    def test_retrieval_and_citations(self):
        self.add()
        self.client.post("/api/documents",json={"title":"Shipping","text":"Shipping to international addresses usually takes five business days."})
        r=self.client.post("/api/ask",json={"question":"What is the returns policy?"}).json()
        self.assertEqual(r["sources"][0]["title"],"Returns Policy")
        self.assertIn("14 days",r["answer"])
        self.assertIn("[1]",r["answer"])
        self.assertEqual(r["grounding"],"retrieved_excerpts")
    def test_unknown_and_delete(self):
        pid=self.add()
        self.assertEqual(self.client.post("/api/ask",json={"question":"quantum astronomy"}).json()["sources"],[])
        self.assertEqual(self.client.delete(f"/api/documents/{pid}").status_code,200)
        self.assertEqual(self.client.delete(f"/api/documents/{pid}").status_code,404)
        self.assertEqual(self.client.post("/api/ask",json={"question":"returns"}).json()["sources"],[])
    def test_validation(self):
        self.assertEqual(self.client.post("/api/documents",json={"title":"x","text":"tiny"}).status_code,422)
        self.assertEqual(self.client.post("/api/ask",json={"question":"returns","top_k":0}).status_code,422)
    def test_provider_requires_consent_and_configuration(self):
        self.add()
        with patch("app.provider.ready",return_value=True), patch("app.provider.generate") as gen:
            self.assertEqual(self.client.post("/api/ask",json={"question":"returns","mode":"openai"}).status_code,400)
            gen.assert_not_called()
        with patch("app.provider.ready",return_value=False):
            self.assertEqual(self.client.post("/api/ask",json={"question":"returns","mode":"openai","consent":True}).status_code,503)
    def test_provider_mock_and_error(self):
        self.add()
        q={"question":"returns","mode":"openai","consent":True}
        with patch("app.provider.ready",return_value=True), patch("app.provider.generate",return_value="14 days [1]") as gen:
            data=self.client.post("/api/ask",json=q).json()
            self.assertEqual(data["grounding"],"model_generated_unverified")
            self.assertEqual(data["answer"],"14 days [1]")
            gen.assert_called_once()
        with patch("app.provider.ready",return_value=True),patch("app.provider.generate",side_effect=ProviderUnavailable("Failed")):
            self.assertEqual(self.client.post("/api/ask",json=q).status_code,502)
    def test_chunk_overlap(self):
        self.assertEqual(chunk_text("a b c d e",size=3,overlap=1),["a b c","c d e"])
        self.assertEqual(retrieve("the",[],3),[])
    def test_persistence(self):
        self.add()
        with TestClient(create_app(self.db)) as c:
            self.assertEqual(c.get("/api/documents").json()[0]["title"],"Returns Policy")
