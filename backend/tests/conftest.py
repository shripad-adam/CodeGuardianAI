"""Test fixtures and mock database configuration."""
import pytest
from bson import ObjectId
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from main import app
from app.core.dependencies import get_db


class MockAsyncCollection:
    """In-memory mock for Motor async collection operations."""
    def __init__(self):
        self.docs = []

    async def find_one(self, query):
        for doc in self.docs:
            match = True
            for k, v in query.items():
                if k == "$or":
                    or_match = False
                    for or_clause in v:
                        for ok, ov in or_clause.items():
                            if doc.get(ok) == ov:
                                or_match = True
                                break
                    if not or_match:
                        match = False
                        break
                elif doc.get(k) != v:
                    match = False
                    break
            if match:
                return doc.copy()
        return None

    async def insert_one(self, document):
        doc_copy = document.copy()
        if "_id" not in doc_copy:
            doc_copy["_id"] = ObjectId()
        self.docs.append(doc_copy)
        
        result = MagicMock()
        result.inserted_id = doc_copy["_id"]
        return result

    async def create_index(self, *args, **kwargs):
        return "index_created"

    async def find_one_and_update(self, filter_query, update_op, return_document=True):
        doc = await self.find_one(filter_query)
        if doc and "$set" in update_op:
            for k, v in update_op["$set"].items():
                doc[k] = v
            # update in stored list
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


class MockAsyncDatabase:
    """Mock database container."""
    def __init__(self):
        self.users = MockAsyncCollection()
        self.code_reviews = MockAsyncCollection()
        self.review_findings = MockAsyncCollection()
        self.optimized_code = MockAsyncCollection()


@pytest.fixture
def mock_db():
    return MockAsyncDatabase()


@pytest.fixture
def client(mock_db):
    app.dependency_overrides[get_db] = lambda: mock_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
