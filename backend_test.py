#!/usr/bin/env python3
"""
VetBuddy Rilascio 0 FASE 2 - pilotAuthorized Gate Testing
Tests the pilotAuthorized flag enforcement on users collection
"""

import requests
import json
import time
import bcrypt
from pymongo import MongoClient
import os
from datetime import datetime
import uuid

# Configuration
BASE_URL = "https://clinic-report-review.preview.emergentagent.com/api"
MONGO_URL = os.getenv("MONGO_URL", "mongodb+srv://mamelifede_db_user:8XjA0yK3dnnyxy0M@cluster0.kk2vrpt.mongodb.net/vetbuddy")
DB_NAME = "vetbuddy"

# Test user prefix for cleanup
TEST_PREFIX = "__pilot_qa__"

# Test results tracking
test_results = {
    "passed": 0,
    "failed": 0,
    "total": 0,
    "details": []
}

def log_test(test_name, passed, message=""):
    """Log test result"""
    test_results["total"] += 1
    if passed:
        test_results["passed"] += 1
        print(f"✅ {test_name}: PASSED {message}")
    else:
        test_results["failed"] += 1
        print(f"❌ {test_name}: FAILED {message}")
    test_results["details"].append({
        "test": test_name,
        "passed": passed,
        "message": message
    })

def hash_password(password):
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def setup_test_users(db):
    """Test 1 - Setup dati fittizi: Create 4 test users directly in MongoDB"""
    print("\n" + "="*80)
    print("TEST 1 - Setup dati fittizi")
    print("="*80)
    
    users_collection = db['users']
    test_password = 'TestPilot123!'
    hashed_pw = hash_password(test_password)
    
    test_users = [
        {
            "id": str(uuid.uuid4()),
            "email": f"{TEST_PREFIX}clinic_auth@vetbuddy.local",
            "password": hashed_pw,
            "name": "QA Clinica Auth",
            "role": "clinic",
            "clinicName": "QA Clinica Auth",
            "pilotAuthorized": True,
            "createdAt": datetime.utcnow().isoformat(),
            "phone": "+39 333 0000001",
            "address": "Via Test 1",
            "city": "Milano"
        },
        {
            "id": str(uuid.uuid4()),
            "email": f"{TEST_PREFIX}clinic_denied@vetbuddy.local",
            "password": hashed_pw,
            "name": "QA Clinica Denied",
            "role": "clinic",
            "clinicName": "QA Clinica Denied",
            "pilotAuthorized": False,
            "createdAt": datetime.utcnow().isoformat(),
            "phone": "+39 333 0000002",
            "address": "Via Test 2",
            "city": "Milano"
        },
        {
            "id": str(uuid.uuid4()),
            "email": f"{TEST_PREFIX}owner_undef@vetbuddy.local",
            "password": hashed_pw,
            "name": "QA Owner Undef",
            "role": "owner",
            "createdAt": datetime.utcnow().isoformat(),
            "phone": "+39 333 0000003"
            # pilotAuthorized field is ABSENT (undefined)
        },
        {
            "id": str(uuid.uuid4()),
            "email": f"{TEST_PREFIX}admin_auth@vetbuddy.local",
            "password": hashed_pw,
            "name": "QA Admin Auth",
            "role": "admin",
            "pilotAuthorized": True,
            "createdAt": datetime.utcnow().isoformat(),
            "phone": "+39 333 0000004"
        }
    ]
    
    try:
        # Insert all test users
        result = users_collection.insert_many(test_users)
        print(f"✅ Created {len(result.inserted_ids)} test users")
        
        # Verify all users exist with correct fields
        for user in test_users:
            db_user = users_collection.find_one({"email": user["email"]})
            if not db_user:
                log_test("Test 1 - User creation", False, f"User {user['email']} not found in DB")
                return None
            
            # Verify fields
            if db_user["role"] != user["role"]:
                log_test("Test 1 - User creation", False, f"User {user['email']} has wrong role")
                return None
            
            if "pilotAuthorized" in user:
                if db_user.get("pilotAuthorized") != user["pilotAuthorized"]:
                    log_test("Test 1 - User creation", False, f"User {user['email']} has wrong pilotAuthorized value")
                    return None
            else:
                # Verify field is absent for owner_undef
                if "pilotAuthorized" in db_user:
                    log_test("Test 1 - User creation", False, f"User {user['email']} should not have pilotAuthorized field")
                    return None
        
        log_test("Test 1 - Setup dati fittizi", True, f"All 4 test users created and verified")
        return test_users
        
    except Exception as e:
        log_test("Test 1 - Setup dati fittizi", False, f"Error: {str(e)}")
        return None

def test_login_authorized(test_users):
    """Test 2 - Login AUTORIZZATO (clinica) entra con ruolo corretto"""
    print("\n" + "="*80)
    print("TEST 2 - Login AUTORIZZATO (clinica)")
    print("="*80)
    
    user_a = next(u for u in test_users if "clinic_auth" in u["email"])
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_a["email"],
                "password": "TestPilot123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 200:
            log_test("Test 2 - Login authorized", False, f"Expected 200, got {response.status_code}: {data}")
            return None
        
        if "token" not in data:
            log_test("Test 2 - Login authorized", False, "No token in response")
            return None
        
        if "user" not in data:
            log_test("Test 2 - Login authorized", False, "No user in response")
            return None
        
        if data["user"]["role"] != "clinic":
            log_test("Test 2 - Login authorized", False, f"Expected role 'clinic', got '{data['user']['role']}'")
            return None
        
        if data["user"].get("pilotAuthorized") != True:
            log_test("Test 2 - Login authorized", False, f"Expected pilotAuthorized=true, got {data['user'].get('pilotAuthorized')}")
            return None
        
        log_test("Test 2 - Login AUTORIZZATO", True, f"Token received, role=clinic, pilotAuthorized=true")
        return data["token"]
        
    except Exception as e:
        log_test("Test 2 - Login authorized", False, f"Error: {str(e)}")
        return None

def test_login_denied_false(test_users):
    """Test 3 - Login NEGATO (clinica con pilotAuthorized:false)"""
    print("\n" + "="*80)
    print("TEST 3 - Login NEGATO (pilotAuthorized:false)")
    print("="*80)
    
    user_b = next(u for u in test_users if "clinic_denied" in u["email"])
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_b["email"],
                "password": "TestPilot123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 403:
            log_test("Test 3 - Login denied (false)", False, f"Expected 403, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 3 - Login denied (false)", False, f"Expected pilotRevoked=true, got {data.get('pilotRevoked')}")
            return False
        
        if "Account non autorizzato al pilot" not in data.get("error", ""):
            log_test("Test 3 - Login denied (false)", False, f"Expected error message about pilot, got: {data.get('error')}")
            return False
        
        if "token" in data:
            log_test("Test 3 - Login denied (false)", False, "Token should not be present in response")
            return False
        
        log_test("Test 3 - Login NEGATO (false)", True, "403 pilotRevoked, no token")
        return True
        
    except Exception as e:
        log_test("Test 3 - Login denied (false)", False, f"Error: {str(e)}")
        return False

def test_login_denied_undefined(test_users):
    """Test 4 - Login NEGATO (campo pilotAuthorized assente)"""
    print("\n" + "="*80)
    print("TEST 4 - Login NEGATO (pilotAuthorized undefined)")
    print("="*80)
    
    user_c = next(u for u in test_users if "owner_undef" in u["email"])
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_c["email"],
                "password": "TestPilot123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 403:
            log_test("Test 4 - Login denied (undefined)", False, f"Expected 403, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 4 - Login denied (undefined)", False, f"Expected pilotRevoked=true, got {data.get('pilotRevoked')}")
            return False
        
        log_test("Test 4 - Login NEGATO (undefined)", True, "403 pilotRevoked for undefined field")
        return True
        
    except Exception as e:
        log_test("Test 4 - Login denied (undefined)", False, f"Error: {str(e)}")
        return False

def test_wrong_password(test_users):
    """Test 5 - Password SBAGLIATA restituisce 401 generico"""
    print("\n" + "="*80)
    print("TEST 5 - Password SBAGLIATA")
    print("="*80)
    
    user_b = next(u for u in test_users if "clinic_denied" in u["email"])
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_b["email"],
                "password": "WrongPassword123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 401:
            log_test("Test 5 - Wrong password", False, f"Expected 401, got {response.status_code}")
            return False
        
        if "Credenziali non valide" not in data.get("error", ""):
            log_test("Test 5 - Wrong password", False, f"Expected 'Credenziali non valide', got: {data.get('error')}")
            return False
        
        if data.get("pilotRevoked") == True:
            log_test("Test 5 - Wrong password", False, "Should not reveal pilotRevoked for wrong password")
            return False
        
        log_test("Test 5 - Password SBAGLIATA", True, "401 generic error, no pilotRevoked leak")
        return True
        
    except Exception as e:
        log_test("Test 5 - Wrong password", False, f"Error: {str(e)}")
        return False

def test_protected_endpoints(token_a):
    """Test 6 - Endpoint protetti con TOKEN_A funzionano"""
    print("\n" + "="*80)
    print("TEST 6 - Endpoint protetti con TOKEN_A")
    print("="*80)
    
    if not token_a:
        log_test("Test 6 - Protected endpoints", False, "No token available")
        return False
    
    headers = {"Authorization": f"Bearer {token_a}"}
    
    # Test /api/auth/me
    try:
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        print(f"/auth/me Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 6a - /auth/me", False, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        if data.get("pilotAuthorized") != True:
            log_test("Test 6a - /auth/me", False, f"Expected pilotAuthorized=true")
            return False
        
        log_test("Test 6a - /auth/me", True, "200 OK, pilotAuthorized=true")
        
    except Exception as e:
        log_test("Test 6a - /auth/me", False, f"Error: {str(e)}")
        return False
    
    # Test /api/appointments
    try:
        response = requests.get(f"{BASE_URL}/appointments", headers=headers)
        print(f"/appointments Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 6b - /appointments", False, f"Expected 200, got {response.status_code}")
            return False
        
        log_test("Test 6b - /appointments", True, "200 OK")
        
    except Exception as e:
        log_test("Test 6b - /appointments", False, f"Error: {str(e)}")
        return False
    
    # Test /api/data/pets
    try:
        response = requests.get(f"{BASE_URL}/data/pets", headers=headers)
        print(f"/data/pets Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 6c - /data/pets", False, f"Expected 200, got {response.status_code}")
            return False
        
        log_test("Test 6c - /data/pets", True, "200 OK")
        
    except Exception as e:
        log_test("Test 6c - /data/pets", False, f"Error: {str(e)}")
        return False
    
    return True

def test_mid_session_revocation(db, test_users, token_a):
    """Test 7 - REVOCA mid-session: aggiorna DB e ritesta TOKEN_A"""
    print("\n" + "="*80)
    print("TEST 7 - REVOCA mid-session")
    print("="*80)
    
    if not token_a:
        log_test("Test 7 - Mid-session revocation", False, "No token available")
        return False
    
    user_a = next(u for u in test_users if "clinic_auth" in u["email"])
    users_collection = db['users']
    
    # Revoke pilotAuthorized
    try:
        users_collection.update_one(
            {"email": user_a["email"]},
            {"$set": {"pilotAuthorized": False}}
        )
        print(f"✅ Set pilotAuthorized=false for {user_a['email']}")
        
        # Verify update
        db_user = users_collection.find_one({"email": user_a["email"]})
        if db_user.get("pilotAuthorized") != False:
            log_test("Test 7 - Mid-session revocation", False, "Failed to update pilotAuthorized in DB")
            return False
        
    except Exception as e:
        log_test("Test 7 - Mid-session revocation", False, f"DB update error: {str(e)}")
        return False
    
    headers = {"Authorization": f"Bearer {token_a}"}
    
    # Test GET /api/auth/me - should be 401 pilotRevoked
    try:
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        print(f"/auth/me Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 401:
            log_test("Test 7a - /auth/me after revoke", False, f"Expected 401, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 7a - /auth/me after revoke", False, f"Expected pilotRevoked=true")
            return False
        
        log_test("Test 7a - /auth/me after revoke", True, "401 pilotRevoked")
        
    except Exception as e:
        log_test("Test 7a - /auth/me after revoke", False, f"Error: {str(e)}")
        return False
    
    # Test GET /api/appointments - should be 401 pilotRevoked
    try:
        response = requests.get(f"{BASE_URL}/appointments", headers=headers)
        print(f"/appointments Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 401:
            log_test("Test 7b - /appointments after revoke", False, f"Expected 401, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 7b - /appointments after revoke", False, f"Expected pilotRevoked=true")
            return False
        
        log_test("Test 7b - /appointments after revoke", True, "401 pilotRevoked")
        
    except Exception as e:
        log_test("Test 7b - /appointments after revoke", False, f"Error: {str(e)}")
        return False
    
    # Test POST /api/data/pets - should be 401 pilotRevoked
    try:
        response = requests.post(
            f"{BASE_URL}/data/pets",
            headers=headers,
            json={"name": "x", "ownerId": "x"}
        )
        print(f"POST /data/pets Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 401:
            log_test("Test 7c - POST /data/pets after revoke", False, f"Expected 401, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 7c - POST /data/pets after revoke", False, f"Expected pilotRevoked=true")
            return False
        
        log_test("Test 7c - POST /data/pets after revoke", True, "401 pilotRevoked")
        
    except Exception as e:
        log_test("Test 7c - POST /data/pets after revoke", False, f"Error: {str(e)}")
        return False
    
    # Test PUT /api/appointments/fake-id - should be 401 pilotRevoked
    try:
        response = requests.put(
            f"{BASE_URL}/appointments/fake-id",
            headers=headers,
            json={"status": "x"}
        )
        print(f"PUT /appointments/fake-id Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 401:
            log_test("Test 7d - PUT /appointments after revoke", False, f"Expected 401, got {response.status_code}")
            return False
        
        if data.get("pilotRevoked") != True:
            log_test("Test 7d - PUT /appointments after revoke", False, f"Expected pilotRevoked=true")
            return False
        
        log_test("Test 7d - PUT /appointments after revoke", True, "401 pilotRevoked")
        
    except Exception as e:
        log_test("Test 7d - PUT /appointments after revoke", False, f"Error: {str(e)}")
        return False
    
    return True

def test_re_authorize(db, test_users, token_a):
    """Test 8 - Ri-autorizza A: TOKEN_A torna a funzionare"""
    print("\n" + "="*80)
    print("TEST 8 - Ri-autorizza A")
    print("="*80)
    
    if not token_a:
        log_test("Test 8 - Re-authorize", False, "No token available")
        return False
    
    user_a = next(u for u in test_users if "clinic_auth" in u["email"])
    users_collection = db['users']
    
    # Re-authorize
    try:
        users_collection.update_one(
            {"email": user_a["email"]},
            {"$set": {"pilotAuthorized": True}}
        )
        print(f"✅ Set pilotAuthorized=true for {user_a['email']}")
        
    except Exception as e:
        log_test("Test 8 - Re-authorize", False, f"DB update error: {str(e)}")
        return False
    
    headers = {"Authorization": f"Bearer {token_a}"}
    
    # Test /api/auth/me - should work now
    try:
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        print(f"/auth/me Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 8 - Re-authorize", False, f"Expected 200, got {response.status_code}")
            return False
        
        log_test("Test 8 - Ri-autorizza A", True, "TOKEN_A works again after re-authorization")
        return True
        
    except Exception as e:
        log_test("Test 8 - Re-authorize", False, f"Error: {str(e)}")
        return False

def test_admin_endpoint(test_users):
    """Test 9 - Admin endpoint /api/admin/pilot-access"""
    print("\n" + "="*80)
    print("TEST 9 - Admin endpoint /api/admin/pilot-access")
    print("="*80)
    
    user_d = next(u for u in test_users if "admin_auth" in u["email"])
    
    # Login as admin
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_d["email"],
                "password": "TestPilot123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 200:
            log_test("Test 9a - Admin login", False, f"Expected 200, got {response.status_code}")
            return None
        
        data = response.json()
        token_admin = data["token"]
        log_test("Test 9a - Admin login", True, "Admin login successful")
        
    except Exception as e:
        log_test("Test 9a - Admin login", False, f"Error: {str(e)}")
        return None
    
    headers = {"Authorization": f"Bearer {token_admin}"}
    
    # GET /api/admin/pilot-access
    try:
        response = requests.get(f"{BASE_URL}/admin/pilot-access", headers=headers)
        print(f"GET /admin/pilot-access Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 9b - GET pilot-access", False, f"Expected 200, got {response.status_code}")
            return None
        
        data = response.json()
        
        if "users" not in data or "stats" not in data:
            log_test("Test 9b - GET pilot-access", False, "Missing users or stats in response")
            return None
        
        # Verify stats
        stats = data["stats"]
        if "total" not in stats or "authorized" not in stats or "notAuthorized" not in stats:
            log_test("Test 9b - GET pilot-access", False, "Missing stats fields")
            return None
        
        # Verify test users are in the list
        test_emails = [u["email"] for u in test_users]
        users_in_response = [u["email"] for u in data["users"]]
        
        for email in test_emails:
            if email not in users_in_response:
                log_test("Test 9b - GET pilot-access", False, f"Test user {email} not in response")
                return None
        
        # Verify no password in response
        for user in data["users"]:
            if "password" in user:
                log_test("Test 9b - GET pilot-access", False, "Password field should not be in response")
                return None
        
        log_test("Test 9b - GET pilot-access", True, f"Stats: total={stats['total']}, authorized={stats['authorized']}, notAuthorized={stats['notAuthorized']}")
        return token_admin
        
    except Exception as e:
        log_test("Test 9b - GET pilot-access", False, f"Error: {str(e)}")
        return None

def test_admin_toggle(test_users, token_admin, db):
    """Test 10 - Admin toggle pilotAuthorized"""
    print("\n" + "="*80)
    print("TEST 10 - Admin toggle pilotAuthorized")
    print("="*80)
    
    if not token_admin:
        log_test("Test 10 - Admin toggle", False, "No admin token available")
        return False
    
    user_b = next(u for u in test_users if "clinic_denied" in u["email"])
    user_d = next(u for u in test_users if "admin_auth" in u["email"])
    
    headers = {"Authorization": f"Bearer {token_admin}"}
    users_collection = db['users']
    
    # Toggle B to true
    try:
        response = requests.post(
            f"{BASE_URL}/admin/pilot-access",
            headers=headers,
            json={"userId": user_b["id"], "pilotAuthorized": True}
        )
        
        print(f"POST /admin/pilot-access (enable B) Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 10a - Toggle B to true", False, f"Expected 200, got {response.status_code}")
            return False
        
        # Verify in DB
        db_user = users_collection.find_one({"email": user_b["email"]})
        if db_user.get("pilotAuthorized") != True:
            log_test("Test 10a - Toggle B to true", False, "pilotAuthorized not updated in DB")
            return False
        
        log_test("Test 10a - Toggle B to true", True, "User B now authorized")
        
    except Exception as e:
        log_test("Test 10a - Toggle B to true", False, f"Error: {str(e)}")
        return False
    
    # Try to login with B - should work now
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={
                "email": user_b["email"],
                "password": "TestPilot123!"
            },
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Login B Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 10b - Login B after enable", False, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        if "token" not in data:
            log_test("Test 10b - Login B after enable", False, "No token in response")
            return False
        
        log_test("Test 10b - Login B after enable", True, "User B can now login")
        
    except Exception as e:
        log_test("Test 10b - Login B after enable", False, f"Error: {str(e)}")
        return False
    
    # Toggle B back to false
    try:
        response = requests.post(
            f"{BASE_URL}/admin/pilot-access",
            headers=headers,
            json={"userId": user_b["id"], "pilotAuthorized": False}
        )
        
        print(f"POST /admin/pilot-access (disable B) Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 10c - Toggle B to false", False, f"Expected 200, got {response.status_code}")
            return False
        
        log_test("Test 10c - Toggle B to false", True, "User B revoked again")
        
    except Exception as e:
        log_test("Test 10c - Toggle B to false", False, f"Error: {str(e)}")
        return False
    
    # Autoprotezione: try to revoke admin's own access
    try:
        response = requests.post(
            f"{BASE_URL}/admin/pilot-access",
            headers=headers,
            json={"userId": user_d["id"], "pilotAuthorized": False}
        )
        
        print(f"POST /admin/pilot-access (self-revoke) Status: {response.status_code}")
        
        if response.status_code != 400:
            log_test("Test 10d - Self-revoke protection", False, f"Expected 400, got {response.status_code}")
            return False
        
        data = response.json()
        if "Non puoi revocare" not in data.get("error", ""):
            log_test("Test 10d - Self-revoke protection", False, f"Expected self-revoke error message")
            return False
        
        log_test("Test 10d - Self-revoke protection", True, "Admin cannot revoke own access")
        
    except Exception as e:
        log_test("Test 10d - Self-revoke protection", False, f"Error: {str(e)}")
        return False
    
    return True

def test_non_admin_blocked(token_a):
    """Test 11 - Non-admin bloccato sull'endpoint admin"""
    print("\n" + "="*80)
    print("TEST 11 - Non-admin bloccato")
    print("="*80)
    
    if not token_a:
        log_test("Test 11 - Non-admin blocked", False, "No clinic token available")
        return False
    
    headers = {"Authorization": f"Bearer {token_a}"}
    
    try:
        response = requests.get(f"{BASE_URL}/admin/pilot-access", headers=headers)
        print(f"GET /admin/pilot-access (clinic token) Status: {response.status_code}")
        
        if response.status_code != 403:
            log_test("Test 11 - Non-admin blocked", False, f"Expected 403, got {response.status_code}")
            return False
        
        data = response.json()
        if "Accesso negato" not in data.get("error", ""):
            log_test("Test 11 - Non-admin blocked", False, f"Expected 'Accesso negato' error")
            return False
        
        log_test("Test 11 - Non-admin blocked", True, "Clinic user blocked from admin endpoint")
        return True
        
    except Exception as e:
        log_test("Test 11 - Non-admin blocked", False, f"Error: {str(e)}")
        return False

def test_public_paths():
    """Test 12 - Path pubblici restano accessibili senza token"""
    print("\n" + "="*80)
    print("TEST 12 - Path pubblici")
    print("="*80)
    
    # Test /api/health
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"GET /health Status: {response.status_code}")
        
        if response.status_code != 200:
            log_test("Test 12a - /health", False, f"Expected 200, got {response.status_code}")
        else:
            log_test("Test 12a - /health", True, "Public health endpoint accessible")
        
    except Exception as e:
        log_test("Test 12a - /health", False, f"Error: {str(e)}")
    
    # Test POST /api/auth/login (should respond, even if 401)
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={"email": "test@test.com", "password": "test"}
        )
        print(f"POST /auth/login Status: {response.status_code}")
        
        # Should respond (401 or 403), not block the request
        if response.status_code in [401, 403]:
            log_test("Test 12b - /auth/login", True, "Login endpoint accessible")
        else:
            log_test("Test 12b - /auth/login", False, f"Unexpected status {response.status_code}")
        
    except Exception as e:
        log_test("Test 12b - /auth/login", False, f"Error: {str(e)}")
    
    # Test POST /api/auth/forgot-password
    try:
        response = requests.post(
            f"{BASE_URL}/auth/forgot-password",
            json={"email": "test@test.com"}
        )
        print(f"POST /auth/forgot-password Status: {response.status_code}")
        
        if response.status_code == 200:
            log_test("Test 12c - /auth/forgot-password", True, "Forgot password endpoint accessible")
        else:
            log_test("Test 12c - /auth/forgot-password", False, f"Expected 200, got {response.status_code}")
        
    except Exception as e:
        log_test("Test 12c - /auth/forgot-password", False, f"Error: {str(e)}")
    
    # Test POST /api/auth/register (should return 403 pilotClosed)
    try:
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json={"email": "test@test.com", "password": "test", "name": "Test", "role": "owner"}
        )
        print(f"POST /auth/register Status: {response.status_code}")
        data = response.json()
        
        if response.status_code == 403 and data.get("pilotClosed") == True:
            log_test("Test 12d - /auth/register", True, "Register returns 403 pilotClosed")
        else:
            log_test("Test 12d - /auth/register", False, f"Expected 403 pilotClosed, got {response.status_code}")
        
    except Exception as e:
        log_test("Test 12d - /auth/register", False, f"Error: {str(e)}")
    
    # Test POST /api/labs/register (should return 403 pilotClosed)
    try:
        response = requests.post(
            f"{BASE_URL}/labs/register",
            json={"email": "test@test.com", "password": "test", "labName": "Test Lab"}
        )
        print(f"POST /labs/register Status: {response.status_code}")
        
        if response.status_code == 403:
            log_test("Test 12e - /labs/register", True, "Labs register returns 403")
        else:
            log_test("Test 12e - /labs/register", False, f"Expected 403, got {response.status_code}")
        
    except Exception as e:
        log_test("Test 12e - /labs/register", False, f"Error: {str(e)}")

def test_user_count(db, initial_count):
    """Test 13 - Conteggio utenti pre/post invariato"""
    print("\n" + "="*80)
    print("TEST 13 - Conteggio utenti")
    print("="*80)
    
    users_collection = db['users']
    
    try:
        final_count = users_collection.count_documents({})
        delta = final_count - initial_count
        
        print(f"Initial count: {initial_count}")
        print(f"Final count: {final_count}")
        print(f"Delta: {delta}")
        
        if delta == 0:
            log_test("Test 13 - User count", True, f"User count unchanged (delta=0)")
            return True
        else:
            log_test("Test 13 - User count", False, f"User count changed (delta={delta})")
            return False
        
    except Exception as e:
        log_test("Test 13 - User count", False, f"Error: {str(e)}")
        return False

def cleanup_test_data(db):
    """Cleanup OBBLIGATORIO: remove all test users"""
    print("\n" + "="*80)
    print("CLEANUP - Removing test data")
    print("="*80)
    
    users_collection = db['users']
    
    try:
        result = users_collection.delete_many({"email": {"$regex": f"^{TEST_PREFIX}"}})
        print(f"✅ Deleted {result.deleted_count} test users")
        
        # Verify cleanup
        remaining = users_collection.count_documents({"email": {"$regex": f"^{TEST_PREFIX}"}})
        if remaining > 0:
            print(f"⚠️ Warning: {remaining} test users still in DB")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Cleanup error: {str(e)}")
        return False

def verify_existing_users(db):
    """Verify existing users (admin, demo, proprietario) return 403 pilotRevoked"""
    print("\n" + "="*80)
    print("VERIFICATION - Existing users without pilotAuthorized flag")
    print("="*80)
    
    users_collection = db['users']
    
    existing_users = [
        "admin@vetbuddy.it",
        "demo@vetbuddy.it",
        "proprietario.demo@vetbuddy.it"
    ]
    
    for email in existing_users:
        user = users_collection.find_one({"email": email})
        if user:
            has_flag = user.get("pilotAuthorized") == True
            print(f"  {email}: pilotAuthorized={user.get('pilotAuthorized', 'undefined')} (has_flag={has_flag})")
        else:
            print(f"  {email}: NOT FOUND in DB")

def main():
    """Main test execution"""
    print("\n" + "="*80)
    print("VetBuddy Rilascio 0 FASE 2 - pilotAuthorized Gate Testing")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"MongoDB: {DB_NAME}")
    print("="*80)
    
    # Connect to MongoDB
    try:
        client = MongoClient(MONGO_URL)
        db = client[DB_NAME]
        print("✅ Connected to MongoDB")
    except Exception as e:
        print(f"❌ Failed to connect to MongoDB: {str(e)}")
        return
    
    # Get initial user count
    users_collection = db['users']
    initial_count = users_collection.count_documents({})
    print(f"Initial user count: {initial_count}")
    
    # Verify existing users
    verify_existing_users(db)
    
    # Run tests
    try:
        # Test 1: Setup
        test_users = setup_test_users(db)
        if not test_users:
            print("❌ Failed to setup test users, aborting")
            return
        
        # Test 2: Login authorized
        token_a = test_login_authorized(test_users)
        
        # Test 3: Login denied (false)
        test_login_denied_false(test_users)
        
        # Test 4: Login denied (undefined)
        test_login_denied_undefined(test_users)
        
        # Test 5: Wrong password
        test_wrong_password(test_users)
        
        # Test 6: Protected endpoints work with valid token
        test_protected_endpoints(token_a)
        
        # Test 7: Mid-session revocation
        test_mid_session_revocation(db, test_users, token_a)
        
        # Test 8: Re-authorize
        test_re_authorize(db, test_users, token_a)
        
        # Test 9: Admin endpoint
        token_admin = test_admin_endpoint(test_users)
        
        # Test 10: Admin toggle
        test_admin_toggle(test_users, token_admin, db)
        
        # Test 11: Non-admin blocked
        test_non_admin_blocked(token_a)
        
        # Test 12: Public paths
        test_public_paths()
        
        # Cleanup
        cleanup_success = cleanup_test_data(db)
        
        # Test 13: User count
        test_user_count(db, initial_count)
        
    except Exception as e:
        print(f"\n❌ Test execution error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Print summary
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"Total tests: {test_results['total']}")
        print(f"Passed: {test_results['passed']} ✅")
        print(f"Failed: {test_results['failed']} ❌")
        print(f"Success rate: {(test_results['passed']/test_results['total']*100):.1f}%")
        print("="*80)
        
        # Close MongoDB connection
        client.close()

if __name__ == "__main__":
    main()
