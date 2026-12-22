# Operations

Install in an isolated environment with Python 3.10 or later and run the test suite with python -m unittest discover -s tests -v.

List sources: python -m preinternet.cli sources list
Inspect a source: python -m preinternet.cli sources inspect rfc-editor
Apply additive migrations: python -m preinternet.cli catalog migrate
Validate catalog: python -m preinternet.cli catalog validate
Source report: python -m preinternet.cli report sources
Discovery report: python -m preinternet.cli report discovery
Dry-run discovery: python -m preinternet.cli discover run rfc-editor --limit 500
Authorized discovery: python -m preinternet.cli discover run rfc-editor --limit 500 --execute
Internet Archive requires an explicit query, for example --query 'identifier:utzoo*'.

Discovery is dry-run by default. --execute explicitly authorizes network access. Jobs are bounded by record limit and runtime. A database backup is recommended before migrations. Do not run multiple writers against the same SQLite catalog without coordinating write access.
