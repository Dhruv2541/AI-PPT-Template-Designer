import requests
import time

BASE_URL = "http://localhost:5000"

def run_tests():
    print("🚀 Starting API Integration Tests...")
    print("-" * 40)

    # 1. Register / Login to get JWT Token
    print("1. Authenticating to get JWT token...")
    auth_response = requests.post(f"{BASE_URL}/auth/register", json={
        "email": f"testuser_{int(time.time())}@example.com",
        "password": "testpassword123"
    })
    
    if auth_response.status_code != 201:
        # If user exists, try to login instead
        auth_response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": "testuser_1@example.com",
            "password": "testpassword123"
        })
        
    try:
        token = auth_response.json().get("token")
        if not token:
            print("❌ Failed to get auth token. Is the Flask server running?")
            return
        print("✅ Successfully authenticated!")
    except Exception as e:
        print("❌ Cannot connect to server. Did you start the Flask backend?")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    print("-" * 40)

    # 2. Test AI Template Generation
    print("2. Testing POST /generate-template (AI Text Generation)...")
    ai_response = requests.post(
        f"{BASE_URL}/generate-template", 
        headers=headers, 
        json={"prompt": "A short test presentation about artificial intelligence"}
    )
    
    if ai_response.status_code == 200:
        data = ai_response.json()
        print("✅ SUCCESS! Generated Template Outline:")
        print(f"   Theme: {data.get('outline', {}).get('theme')}")
        print(f"   Slides generated: {len(data.get('outline', {}).get('slides', []))}")
    else:
        print(f"❌ FAILED! Expected 200 but got {ai_response.status_code}")
        print(ai_response.text)

    print("-" * 40)

    # 3. Test Image Generation
    print("3. Testing POST /generate-image (Flux Image API)...")
    img_response = requests.post(
        f"{BASE_URL}/generate-image", 
        headers=headers, 
        json={"image_prompt": "A futuristic city skyline"}
    )
    
    if img_response.status_code == 200:
        data = img_response.json()
        print("✅ SUCCESS! Generated Image URL:")
        print(f"   URL: {data.get('image_url')}")
    else:
        print(f"❌ FAILED! Expected 200 but got {img_response.status_code}")
        print(img_response.text)

    print("-" * 40)

    # 4. Test PPT Export
    # NOTE: We need a valid template ID for this, so let's save a quick mock template first
    print("4. Testing POST /export-ppt (File Generation)...")
    
    mock_template = {
        "theme": "modern",
        "slides": [{"id": "slide_1", "title": "Test Slide", "type": "title", "elements": []}]
    }
    
    save_res = requests.post(f"{BASE_URL}/save-template", headers=headers, json=mock_template)
    
    if save_res.status_code == 200 and "template" in save_res.json():
        template_id = save_res.json()["template"]["id"]
        
        export_response = requests.post(
            f"{BASE_URL}/export-ppt", 
            headers=headers, 
            json={"template_id": template_id}
        )
        
        if export_response.status_code == 200:
            data = export_response.json()
            print("✅ SUCCESS! Generated Downloadable PPTX URL:")
            print(f"   URL: {data.get('download_url')}")
        else:
            print(f"❌ FAILED! Expected 200 but got {export_response.status_code}")
            print(export_response.text)
    else:
        print("❌ Cannot test Export: Could not save a mock template successfully.")

    print("-" * 40)
    print("🏁 Tests complete!")

if __name__ == "__main__":
    run_tests()
