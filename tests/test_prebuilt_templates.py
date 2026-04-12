#!/usr/bin/env python
"""
test_prebuilt_templates.py
Verification script for prebuilt templates feature.

Usage:
    python test_prebuilt_templates.py
"""
import sys
from pathlib import Path
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.app import create_app
from backend.models import db, PrebuiltTemplate


def print_header(text):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}")


def print_success(text):
    """Print success message."""
    print(f"✓ {text}")


def print_error(text):
    """Print error message."""
    print(f"✗ {text}")


def print_info(text):
    """Print info message."""
    print(f"ℹ {text}")


def test_database_connection():
    """Test database connection."""
    print_header("Testing Database Connection")

    try:
        app = create_app()
        with app.app_context():
            db.session.execute(db.text('SELECT 1'))
            print_success("Database connection successful")
            return True
    except Exception as e:
        print_error(f"Database connection failed: {e}")
        return False


def test_table_exists():
    """Test if prebuilt_templates table exists."""
    print_header("Testing PrebuiltTemplates Table")

    try:
        app = create_app()
        with app.app_context():
            # Try to query the table
            count = PrebuiltTemplate.query.count()
            print_success(f"Table exists with {count} templates")
            return True
    except Exception as e:
        print_error(f"Table check failed: {e}")
        return False


def test_sample_data():
    """Test if sample data exists."""
    print_header("Testing Sample Data")

    try:
        app = create_app()
        with app.app_context():
            templates = PrebuiltTemplate.query.all()

            if not templates:
                print_error("No templates found in database")
                print_info("Run: python backend/seeds/seed_prebuilt_templates.py")
                return False

            print_success(f"Found {len(templates)} templates")
            for i, template in enumerate(templates, 1):
                print(f"  {i}. {template.name}")
                print(f"     ID: {template.id}")
                print(f"     Description: {template.description[:50]}...")
                print(f"     PPT File: {template.ppt_file_url[:40]}...")

            return True
    except Exception as e:
        print_error(f"Sample data check failed: {e}")
        return False


def test_model_fields():
    """Test if model has all required fields."""
    print_header("Testing Model Fields")

    try:
        app = create_app()
        with app.app_context():
            template = PrebuiltTemplate.query.first()

            if not template:
                print_info("No templates to test, skipping...")
                return True

            required_fields = ['id', 'name', 'description', 'preview_image_url', 'ppt_file_url', 'created_at']
            template_dict = template.to_dict()

            missing = [f for f in required_fields if f not in template_dict]

            if missing:
                print_error(f"Missing fields: {missing}")
                return False

            print_success("All required fields present")
            print("\nTemplate JSON structure:")
            print(json.dumps(template_dict, indent=2))

            return True
    except Exception as e:
        print_error(f"Model field check failed: {e}")
        return False


def test_api_endpoints():
    """Test API endpoints (mock test)."""
    print_header("Testing API Endpoints")

    try:
        app = create_app()
        client = app.test_client()

        # Test GET /prebuilt-templates
        response = client.get('/prebuilt-templates')
        if response.status_code == 200:
            data = response.get_json()
            if 'success' in data and 'templates' in data:
                print_success(f"GET /prebuilt-templates → {response.status_code}")
                print(f"  Response: {len(data['templates'])} templates")
            else:
                print_error(f"Invalid response format: {data}")
                return False
        else:
            print_error(f"GET /prebuilt-templates → {response.status_code}")
            return False

        # Test GET /prebuilt-templates/<id>
        response = client.get('/prebuilt-templates/1')
        if response.status_code in [200, 404]:
            print_success(f"GET /prebuilt-templates/<id> → {response.status_code}")
        else:
            print_error(f"GET /prebuilt-templates/<id> → {response.status_code}")
            return False

        # Test GET /download-template/<id>
        response = client.get('/download-template/1')
        if response.status_code in [200, 404]:
            print_success(f"GET /download-template/<id> → {response.status_code}")
        else:
            print_error(f"GET /download-template/<id> → {response.status_code}")
            return False

        return True

    except Exception as e:
        print_error(f"API endpoint test failed: {e}")
        return False


def test_supabase_urls():
    """Test if Supabase URLs are valid."""
    print_header("Testing Supabase URLs")

    try:
        app = create_app()
        with app.app_context():
            templates = PrebuiltTemplate.query.all()

            if not templates:
                print_info("No templates to test")
                return True

            all_valid = True
            for template in templates:
                url = template.ppt_file_url

                # Basic URL validation
                if not url or not url.startswith('http'):
                    print_error(f"{template.name}: Invalid URL format")
                    all_valid = False
                elif 'supabase.co' not in url and '/static/' not in url:
                    print_info(f"{template.name}: URL doesn't appear to be Supabase or static")
                else:
                    print_success(f"{template.name}: Valid URL format")

            return all_valid

    except Exception as e:
        print_error(f"Supabase URL test failed: {e}")
        return False


def run_all_tests():
    """Run all tests."""
    print("\n")
    print("  ╔════════════════════════════════════════════════════════════╗")
    print("  ║   PPT Template Designer - Prebuilt Templates Test Suite    ║")
    print("  ╚════════════════════════════════════════════════════════════╝")

    tests = [
        ("Database Connection", test_database_connection),
        ("Table Exists", test_table_exists),
        ("Sample Data", test_sample_data),
        ("Model Fields", test_model_fields),
        ("API Endpoints", test_api_endpoints),
        ("Supabase URLs", test_supabase_urls)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print_error(f"Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Print summary
    print_header("Test Summary")
    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} {test_name}")

    print(f"\n{passed}/{total} tests passed")

    if passed == total:
        print_success("All tests passed! ✓")
        return True
    else:
        print_error(f"{total - passed} test(s) failed")
        print_info("Check the output above for details")
        return False


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
