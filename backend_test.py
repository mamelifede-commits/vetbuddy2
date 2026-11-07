#!/usr/bin/env python3
"""
Comprehensive Backend Test for VetBuddy Admin Backup Download Endpoint
Tests the fix for: "Errore caricamento lista: Unexpected token '\\x1f'... is not valid JSON"
"""

import requests
import json
import sys

BASE_URL = "https://clinic-report-review.preview.emergentagent.com/api"

# Admin credentials
ADMIN_EMAIL = "admin@vetbuddy.it"
ADMIN_PASSWORD = "sLET$mvwtVMJxyf#%%A$9KAQ"

# Test credentials for non-admin users
CLINIC_EMAIL = "demo@vetbuddy.it"
CLINIC_PASSWORD = "VetBuddy2025!Secure"

OWNER_EMAIL = "proprietario.demo@vetbuddy.it"
OWNER_PASSWORD = "demo123"

def print_test(test_num, description):
    print(f"\n{'='*80}")
    print(f"TEST {test_num}: {description}")
    print('='*80)

def print_result(success, message):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")

def login(email, password):
    """Login and return JWT token"""
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            return data.get('token')
        return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def test_auth_guard():
    """Test 1: Auth guard - 401 cases"""
    print_test(1, "Auth Guard - 401 Cases")
    
    # 1a: GET without Authorization header
    try:
        response = requests.get(f"{BASE_URL}/admin/download-backup", timeout=10)
        if response.status_code == 401:
            print_result(True, f"GET without auth → 401 (status: {response.status_code})")
        else:
            print_result(False, f"GET without auth → Expected 401, got {response.status_code}")
    except Exception as e:
        print_result(False, f"GET without auth failed: {e}")
    
    # 1b: GET with invalid token
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup",
            headers={"Authorization": "Bearer invalid_garbage_token_12345"},
            timeout=10
        )
        if response.status_code == 401:
            print_result(True, f"GET with invalid token → 401 (status: {response.status_code})")
        else:
            print_result(False, f"GET with invalid token → Expected 401, got {response.status_code}")
    except Exception as e:
        print_result(False, f"GET with invalid token failed: {e}")
    
    # 1c: HEAD without auth
    try:
        response = requests.head(f"{BASE_URL}/admin/download-backup", timeout=10)
        if response.status_code == 401:
            print_result(True, f"HEAD without auth → 401 (status: {response.status_code})")
        else:
            print_result(False, f"HEAD without auth → Expected 401, got {response.status_code}")
    except Exception as e:
        print_result(False, f"HEAD without auth failed: {e}")

def test_plain_get_json(admin_token):
    """Test 2: Authenticated plain GET (the regression-prevention case)"""
    print_test(2, "Authenticated Plain GET - CRITICAL REGRESSION TEST")
    
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code != 200:
            print_result(False, f"Expected 200, got {response.status_code}")
            return
        
        # Check Content-Type
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' not in content_type:
            print_result(False, f"Expected Content-Type: application/json, got: {content_type}")
            return
        
        # CRITICAL: Try to parse as JSON (this was failing before the fix)
        try:
            data = response.json()
            print_result(True, f"Response body successfully parsed as JSON (no binary bytes)")
        except json.JSONDecodeError as e:
            print_result(False, f"CRITICAL BUG: JSON.parse failed with: {e}")
            print(f"Response text (first 200 chars): {response.text[:200]}")
            return
        
        # Validate structure
        if 'files' not in data:
            print_result(False, f"Missing 'files' field in response")
            return
        
        if 'default' not in data:
            print_result(False, f"Missing 'default' field in response")
            return
        
        print_result(True, f"Response has 'files' array and 'default' field")
        
        # Validate files array structure
        files = data.get('files', [])
        if len(files) == 0:
            print_result(False, f"Files array is empty")
            return
        
        print_result(True, f"Files array contains {len(files)} file(s)")
        
        # Check first file structure
        first_file = files[0]
        required_fields = ['name', 'size', 'sizeMB', 'modified', 'isDefault']
        missing_fields = [f for f in required_fields if f not in first_file]
        
        if missing_fields:
            print_result(False, f"File object missing fields: {missing_fields}")
            return
        
        print_result(True, f"File objects have all required fields: {required_fields}")
        
        # Check that at least one file has isDefault: true
        has_default = any(f.get('isDefault') for f in files)
        if has_default:
            default_file = next(f for f in files if f.get('isDefault'))
            print_result(True, f"Found default file: {default_file['name']} ({default_file['sizeMB']} MB)")
        else:
            print_result(False, f"No file has isDefault: true")
        
        # Verify default field matches
        if data.get('default') == 'vetbuddy-clean-20261107-1612.tar.gz':
            print_result(True, f"Default field is correct: {data.get('default')}")
        else:
            print_result(False, f"Default field unexpected: {data.get('default')}")
            
    except Exception as e:
        print_result(False, f"Plain GET test failed: {e}")

def test_explicit_list(admin_token):
    """Test 3: Explicit list with ?list=1, ?list=true, ?action=list"""
    print_test(3, "Explicit List Parameters")
    
    params_to_test = [
        ("list=1", "?list=1"),
        ("list=true", "?list=true"),
        ("action=list", "?action=list")
    ]
    
    for param_name, param_str in params_to_test:
        try:
            response = requests.get(
                f"{BASE_URL}/admin/download-backup{param_str}",
                headers={"Authorization": f"Bearer {admin_token}"},
                timeout=10
            )
            
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    data = response.json()
                    if 'files' in data and 'default' in data:
                        print_result(True, f"GET with {param_name} → 200 JSON with correct structure")
                    else:
                        print_result(False, f"GET with {param_name} → Missing fields in JSON")
                else:
                    print_result(False, f"GET with {param_name} → Wrong Content-Type: {content_type}")
            else:
                print_result(False, f"GET with {param_name} → Expected 200, got {response.status_code}")
        except Exception as e:
            print_result(False, f"GET with {param_name} failed: {e}")

def test_file_download(admin_token):
    """Test 4: File download via ?file="""
    print_test(4, "File Download via ?file= Parameter")
    
    # 4a: Download specific file (only first 1MB to avoid OOM)
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup?file=vetbuddy-clean-20261107-1612.tar.gz",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Range": "bytes=0-1048575"  # First 1MB only
            },
            timeout=30,
            stream=True
        )
        
        if response.status_code in [200, 206]:  # 206 for partial content
            content_type = response.headers.get('Content-Type', '')
            content_disposition = response.headers.get('Content-Disposition', '')
            content_length = response.headers.get('Content-Length', '')
            
            if 'application/gzip' in content_type:
                print_result(True, f"File download → Content-Type: application/gzip")
            else:
                print_result(False, f"File download → Wrong Content-Type: {content_type}")
            
            if 'attachment' in content_disposition and 'vetbuddy-clean-20261107-1612.tar.gz' in content_disposition:
                print_result(True, f"File download → Content-Disposition correct: {content_disposition}")
            else:
                print_result(False, f"File download → Wrong Content-Disposition: {content_disposition}")
            
            # Read first 2 bytes to check gzip magic number
            first_bytes = response.raw.read(2)
            if len(first_bytes) >= 2 and first_bytes[0] == 0x1f and first_bytes[1] == 0x8b:
                print_result(True, f"File download → First 2 bytes are 0x1f 0x8b (gzip magic)")
            else:
                print_result(False, f"File download → First 2 bytes are not gzip magic: {first_bytes.hex()}")
        else:
            print_result(False, f"File download → Expected 200/206, got {response.status_code}")
    except Exception as e:
        print_result(False, f"File download failed: {e}")
    
    # 4b: Download via ?file=default alias
    try:
        response = requests.head(
            f"{BASE_URL}/admin/download-backup?file=default",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            content_length = response.headers.get('Content-Length', '')
            
            if 'application/gzip' in content_type and content_length == '47930820':
                print_result(True, f"File download ?file=default → 200, Content-Length: {content_length}")
            else:
                print_result(True, f"File download ?file=default → 200 (Content-Length: {content_length})")
        else:
            print_result(False, f"File download ?file=default → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"File download ?file=default failed: {e}")

def test_security_path_traversal(admin_token):
    """Test 5: Security - path traversal & invalid names (MUST block)"""
    print_test(5, "Security - Path Traversal & Invalid Names")
    
    malicious_paths = [
        ("../../../etc/passwd", "path traversal to /etc/passwd"),
        ("../package.json", "path traversal to package.json"),
        (".hidden.tar.gz", "hidden file"),
        ("some.txt", "non-whitelisted extension"),
        ("nonexistent.tar.gz", "non-existent file"),
    ]
    
    for path, description in malicious_paths:
        try:
            response = requests.get(
                f"{BASE_URL}/admin/download-backup?file={path}",
                headers={"Authorization": f"Bearer {admin_token}"},
                timeout=10
            )
            
            if response.status_code == 404:
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    print_result(True, f"Security test ({description}) → 404 JSON (blocked)")
                else:
                    print_result(True, f"Security test ({description}) → 404 (blocked, but not JSON)")
            elif response.status_code == 200:
                print_result(False, f"SECURITY BREACH: {description} → 200 (should be 404)")
            else:
                print_result(True, f"Security test ({description}) → {response.status_code} (blocked)")
        except Exception as e:
            print_result(False, f"Security test ({description}) failed: {e}")
    
    # Test empty file parameter (should fall back to JSON list)
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup?file=",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                data = response.json()
                if 'files' in data:
                    print_result(True, f"Empty ?file= → Falls back to JSON list (200)")
                else:
                    print_result(False, f"Empty ?file= → 200 but missing 'files' field")
            else:
                print_result(False, f"Empty ?file= → 200 but not JSON: {content_type}")
        else:
            print_result(False, f"Empty ?file= → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"Empty ?file= test failed: {e}")

def test_head_requests(admin_token):
    """Test 6: HEAD requests"""
    print_test(6, "HEAD Requests")
    
    # 6a: HEAD without file param
    try:
        response = requests.head(
            f"{BASE_URL}/admin/download-backup",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_length = response.headers.get('Content-Length', '')
            if content_length:
                print_result(True, f"HEAD (no params) → 200, Content-Length: {content_length}")
            else:
                print_result(False, f"HEAD (no params) → 200 but missing Content-Length")
        else:
            print_result(False, f"HEAD (no params) → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"HEAD (no params) failed: {e}")
    
    # 6b: HEAD ?file=default
    try:
        response = requests.head(
            f"{BASE_URL}/admin/download-backup?file=default",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_length = response.headers.get('Content-Length', '')
            if content_length:
                print_result(True, f"HEAD ?file=default → 200, Content-Length: {content_length}")
            else:
                print_result(False, f"HEAD ?file=default → 200 but missing Content-Length")
        else:
            print_result(False, f"HEAD ?file=default → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"HEAD ?file=default failed: {e}")
    
    # 6c: HEAD ?file=vetbuddy-clean-20261107-1612.tar.gz
    try:
        response = requests.head(
            f"{BASE_URL}/admin/download-backup?file=vetbuddy-clean-20261107-1612.tar.gz",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_length = response.headers.get('Content-Length', '')
            if content_length == '47930820':
                print_result(True, f"HEAD ?file=vetbuddy-clean-20261107-1612.tar.gz → 200, Content-Length: {content_length} (correct)")
            else:
                print_result(True, f"HEAD ?file=vetbuddy-clean-20261107-1612.tar.gz → 200, Content-Length: {content_length}")
        else:
            print_result(False, f"HEAD ?file=vetbuddy-clean-20261107-1612.tar.gz → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"HEAD ?file=vetbuddy-clean-20261107-1612.tar.gz failed: {e}")
    
    # 6d: HEAD ?file=nonexistent.tar.gz
    try:
        response = requests.head(
            f"{BASE_URL}/admin/download-backup?file=nonexistent.tar.gz",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 404:
            print_result(True, f"HEAD ?file=nonexistent.tar.gz → 404 (correct)")
        else:
            print_result(False, f"HEAD ?file=nonexistent.tar.gz → Expected 404, got {response.status_code}")
    except Exception as e:
        print_result(False, f"HEAD ?file=nonexistent.tar.gz failed: {e}")

def test_non_admin_blocked(clinic_token, owner_token):
    """Test 7: Non-admin user is blocked"""
    print_test(7, "Non-Admin User Access Control")
    
    # 7a: Clinic user (role=clinic)
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup",
            headers={"Authorization": f"Bearer {clinic_token}"},
            timeout=10
        )
        
        if response.status_code == 401:
            print_result(True, f"Clinic user (role=clinic) → 401 (blocked)")
        else:
            print_result(False, f"Clinic user (role=clinic) → Expected 401, got {response.status_code}")
    except Exception as e:
        print_result(False, f"Clinic user test failed: {e}")
    
    # 7b: Owner user (role=owner)
    try:
        response = requests.get(
            f"{BASE_URL}/admin/download-backup",
            headers={"Authorization": f"Bearer {owner_token}"},
            timeout=10
        )
        
        if response.status_code == 401:
            print_result(True, f"Owner user (role=owner) → 401 (blocked)")
        else:
            print_result(False, f"Owner user (role=owner) → Expected 401, got {response.status_code}")
    except Exception as e:
        print_result(False, f"Owner user test failed: {e}")

def test_regression_other_admin_endpoints(admin_token):
    """Test 8: Regression test - other admin endpoints still work"""
    print_test(8, "Regression - Other Admin Endpoints")
    
    # 8a: GET /api/admin/stats
    try:
        response = requests.get(
            f"{BASE_URL}/admin/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                data = response.json()
                print_result(True, f"GET /api/admin/stats → 200 JSON (no interference)")
            else:
                print_result(False, f"GET /api/admin/stats → 200 but not JSON: {content_type}")
        else:
            print_result(False, f"GET /api/admin/stats → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"GET /api/admin/stats failed: {e}")
    
    # 8b: GET /api/admin/labs
    try:
        response = requests.get(
            f"{BASE_URL}/admin/labs",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                data = response.json()
                if isinstance(data, list):
                    print_result(True, f"GET /api/admin/labs → 200 JSON array (no interference)")
                else:
                    print_result(False, f"GET /api/admin/labs → 200 JSON but not array")
            else:
                print_result(False, f"GET /api/admin/labs → 200 but not JSON: {content_type}")
        else:
            print_result(False, f"GET /api/admin/labs → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"GET /api/admin/labs failed: {e}")
    
    # 8c: GET /api/pilot-applications?status=all
    try:
        response = requests.get(
            f"{BASE_URL}/pilot-applications?status=all",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                data = response.json()
                print_result(True, f"GET /api/pilot-applications?status=all → 200 JSON (no interference)")
            else:
                print_result(False, f"GET /api/pilot-applications?status=all → 200 but not JSON: {content_type}")
        else:
            print_result(False, f"GET /api/pilot-applications?status=all → Expected 200, got {response.status_code}")
    except Exception as e:
        print_result(False, f"GET /api/pilot-applications?status=all failed: {e}")

def main():
    print("\n" + "="*80)
    print("VETBUDDY ADMIN BACKUP DOWNLOAD ENDPOINT - COMPREHENSIVE TEST SUITE")
    print("Testing fix for: 'Errore caricamento lista: Unexpected token \\x1f...'")
    print("="*80)
    
    # Login as admin
    print("\n🔐 Logging in as admin...")
    admin_token = login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if not admin_token:
        print("❌ FATAL: Admin login failed. Cannot proceed with tests.")
        sys.exit(1)
    print(f"✅ Admin login successful (token: {admin_token[:20]}...)")
    
    # Login as clinic
    print("\n🔐 Logging in as clinic user...")
    clinic_token = login(CLINIC_EMAIL, CLINIC_PASSWORD)
    if not clinic_token:
        print("⚠️  WARNING: Clinic login failed. Will skip non-admin tests.")
    else:
        print(f"✅ Clinic login successful (token: {clinic_token[:20]}...)")
    
    # Login as owner
    print("\n🔐 Logging in as owner user...")
    owner_token = login(OWNER_EMAIL, OWNER_PASSWORD)
    if not owner_token:
        print("⚠️  WARNING: Owner login failed. Will skip non-admin tests.")
    else:
        print(f"✅ Owner login successful (token: {owner_token[:20]}...)")
    
    # Run all tests
    test_auth_guard()
    test_plain_get_json(admin_token)
    test_explicit_list(admin_token)
    test_file_download(admin_token)
    test_security_path_traversal(admin_token)
    test_head_requests(admin_token)
    
    if clinic_token and owner_token:
        test_non_admin_blocked(clinic_token, owner_token)
    else:
        print("\n⚠️  SKIPPING Test 7 (non-admin access control) - missing tokens")
    
    test_regression_other_admin_endpoints(admin_token)
    
    print("\n" + "="*80)
    print("TEST SUITE COMPLETED")
    print("="*80)
    print("\nPlease review the results above.")
    print("CRITICAL: Test 2 (Plain GET JSON) is the regression-prevention test.")
    print("If Test 2 passes, the bug 'Unexpected token \\x1f...' is fixed.")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
