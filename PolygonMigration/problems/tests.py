from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from problems.storage import (
    BaseStorage,
    S3CompatibleStorage,
    StorageConfigError,
    get_storage,
)


class MemoryStorage(BaseStorage):
    """In-memory provider so the shared upload and delete behaviour can be tested without a server."""

    def __init__(self):
        self.objects = {}

    def upload_bytes(self, key, data):
        self.objects[key] = data

    def delete_prefix(self, prefix):
        for key in list(self.objects):
            if key.startswith(prefix):
                del self.objects[key]

    def list_keys(self, prefix):
        return [key for key in self.objects if key.startswith(prefix)]


class StorageLayoutTests(SimpleTestCase):
    def test_test_case_keys_are_zero_padded(self):
        self.assertEqual(BaseStorage.test_case_key(3, 1), "test_cases/3/01")
        self.assertEqual(BaseStorage.test_case_key(3, 1, is_output=True), "test_cases/3/01.a")
        self.assertEqual(BaseStorage.test_case_key(3, 15), "test_cases/3/15")
        self.assertEqual(BaseStorage.test_case_key(3, 15, is_output=True), "test_cases/3/15.a")

    def test_upload_test_case_writes_input_and_output(self):
        storage = MemoryStorage()
        storage.upload_test_case(2, 1, "1 2\n", "3\n")
        self.assertEqual(storage.objects["test_cases/2/01"], b"1 2\n")
        self.assertEqual(storage.objects["test_cases/2/01.a"], b"3\n")

    def test_empty_problem_removes_only_that_problem(self):
        storage = MemoryStorage()
        storage.upload_test_case(1, 1, "a", "b")
        storage.upload_test_case(2, 1, "c", "d")
        storage.empty_problem(1)
        self.assertNotIn("test_cases/1/01", storage.objects)
        self.assertEqual(storage.objects["test_cases/2/01"], b"c")


MINIO_SETTINGS = dict(
    STORAGE_PROVIDER="minio",
    MINIO_ENDPOINT="localhost:9000",
    MINIO_ACCESS_KEY="access",
    MINIO_SECRET_KEY="secret",
    MINIO_BUCKET_NAME="testcases",
    MINIO_SECURE=False,
)


@override_settings(**MINIO_SETTINGS)
class GetStorageTests(SimpleTestCase):
    @patch("boto3.client")
    def test_minio_builds_an_s3_client(self, client):
        storage = get_storage()
        self.assertIsInstance(storage, S3CompatibleStorage)
        self.assertEqual(storage.bucket_name, "testcases")
        kwargs = client.call_args.kwargs
        self.assertEqual(kwargs["endpoint_url"], "http://localhost:9000")
        self.assertEqual(kwargs["aws_access_key_id"], "access")
        self.assertEqual(kwargs["aws_secret_access_key"], "secret")

    @override_settings(STORAGE_PROVIDER="s3")
    @patch("boto3.client")
    def test_s3_alias_uses_the_same_client(self, client):
        storage = get_storage()
        self.assertIsInstance(storage, S3CompatibleStorage)
        client.assert_called_once()

    @override_settings(MINIO_BUCKET_NAME="")
    def test_missing_minio_setting_raises(self):
        with self.assertRaises(StorageConfigError) as caught:
            get_storage()
        self.assertIn("MINIO_BUCKET_NAME", str(caught.exception))

    @override_settings(STORAGE_PROVIDER="gcs")
    def test_unknown_provider_raises(self):
        with self.assertRaises(StorageConfigError) as caught:
            get_storage()
        self.assertIn("gcs", str(caught.exception))

    @override_settings(
        STORAGE_PROVIDER="azure",
        AZURE_STORAGE_ACCOUNT_URL="",
        AZURE_TENANT_ID="",
        AZURE_CLIENT_ID="",
        AZURE_USERNAME="",
        AZURE_PASSWORD="",
        AZURE_CONTAINER_NAME="",
    )
    def test_azure_missing_settings_raises_before_connecting(self):
        with self.assertRaises(StorageConfigError) as caught:
            get_storage()
        self.assertIn("AZURE_STORAGE_ACCOUNT_URL", str(caught.exception))


class S3CompatibleStorageTests(SimpleTestCase):
    def test_upload_and_delete_use_the_bucket(self):
        client = MagicMock()
        client.get_paginator.return_value.paginate.return_value = [
            {"Contents": [{"Key": "test_cases/2/01"}, {"Key": "test_cases/2/01.a"}]}
        ]
        storage = S3CompatibleStorage.__new__(S3CompatibleStorage)
        storage.bucket_name = "testcases"
        storage._client = client

        storage.upload_bytes("test_cases/2/01", b"1 2")
        client.put_object.assert_called_once_with(
            Bucket="testcases", Key="test_cases/2/01", Body=b"1 2"
        )

        storage.delete_prefix("test_cases/2/")
        client.delete_objects.assert_called_once_with(
            Bucket="testcases",
            Delete={"Objects": [{"Key": "test_cases/2/01"}, {"Key": "test_cases/2/01.a"}]},
        )
