"""Test fixtures and mock database configuration."""
import pytest
from bson import ObjectId
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from main import app
from app.core.dependencies import get_db


class MockCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, key_or_list, direction=None):
        return self

    def skip(self, count):
        self._docs = self._docs[count:]
        return self

    def limit(self, count):
        self._docs = self._docs[:count]
        return self

    async def to_list(self, length=None):
        if length is not None:
            return [d.copy() for d in self._docs[:length]]
        return [d.copy() for d in self._docs]


class MockAsyncCollection:
    """In-memory mock for Motor async collection operations."""
    def __init__(self):
        self.docs = []

    def _matches(self, doc, query):
        for k, v in query.items():
            if k == "$or":
                or_match = False
                for or_clause in v:
                    for ok, ov in or_clause.items():
                        if doc.get(ok) == ov:
                            or_match = True
                            break
                if not or_match:
                    return False
            elif doc.get(k) != v:
                return False
        return True

    async def find_one(self, query):
        for doc in self.docs:
            if self._matches(doc, query):
                return doc.copy()
        return None

    def find(self, query=None):
        query = query or {}
        matched = [d for d in self.docs if self._matches(d, query)]
        return MockCursor(matched)

    async def count_documents(self, query=None):
        query = query or {}
        matched = [d for d in self.docs if self._matches(d, query)]
        return len(matched)

    async def insert_one(self, document):
        doc_copy = document.copy()
        if "_id" not in doc_copy:
            doc_copy["_id"] = ObjectId()
        self.docs.append(doc_copy)
        
        result = MagicMock()
        result.inserted_id = doc_copy["_id"]
        return result

    async def insert_many(self, documents):
        inserted_ids = []
        for doc in documents:
            doc_copy = doc.copy()
            if "_id" not in doc_copy:
                doc_copy["_id"] = ObjectId()
            self.docs.append(doc_copy)
            inserted_ids.append(doc_copy["_id"])
        
        result = MagicMock()
        result.inserted_ids = inserted_ids
        return result

    async def create_index(self, *args, **kwargs):
        return "index_created"

    async def find_one_and_update(self, filter_query, update_op, return_document=True):
        doc = await self.find_one(filter_query)
        if doc and "$set" in update_op:
            for k, v in update_op["$set"].items():
                doc[k] = v
            for i, d in enumerate(self.docs):
                if d["_id"] == doc["_id"]:
                    self.docs[i] = doc.copy()
                    break
            return doc.copy()
        return None

    async def update_one(self, filter_query, update_op):
        doc = await self.find_one(filter_query)
        if doc and "$set" in update_op:
            for k, v in update_op["$set"].items():
                doc[k] = v
            for i, d in enumerate(self.docs):
                if d["_id"] == doc["_id"]:
                    self.docs[i] = doc.copy()
                    break
        result = MagicMock()
        result.modified_count = 1 if doc else 0
        return result

    async def delete_one(self, filter_query):
        for i, d in enumerate(self.docs):
            if self._matches(d, filter_query):
                del self.docs[i]
                res = MagicMock()
                res.deleted_count = 1
                return res
        res = MagicMock()
        res.deleted_count = 0
        return res

    async def delete_many(self, filter_query):
        before = len(self.docs)
        self.docs = [d for d in self.docs if not self._matches(d, filter_query)]
        res = MagicMock()
        res.deleted_count = before - len(self.docs)
        return res


class MockAsyncDatabase:
    """Mock database container."""
    def __init__(self):
        self.users = MockAsyncCollection()
        self.code_reviews = MockAsyncCollection()
        self.review_findings = MockAsyncCollection()
        self.optimized_code = MockAsyncCollection()
        self.repo_analyses = MockAsyncCollection()
        self.repo_file_results = MockAsyncCollection()


@pytest.fixture
def mock_db():
    return MockAsyncDatabase()


@pytest.fixture
def client(mock_db):
    app.dependency_overrides[get_db] = lambda: mock_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
