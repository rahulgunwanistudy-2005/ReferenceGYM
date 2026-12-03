import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://localhost/refgym_test"
)
os.environ["RUN_WORKER"] = "false"
os.environ["ADMIN_TOKEN"] = "test-admin-token"  # noqa: S105
os.environ["GEMINI_API_KEY"] = ""
os.environ["ANTHROPIC_API_KEY"] = ""
