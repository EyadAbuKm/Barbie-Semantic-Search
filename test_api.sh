#!/bin/bash

BASE_URL="http://127.0.0.1:8000"
API_KEY="XkuvpGxZsy9FUZAxikyArbRIASnQMTBv"

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_header() {
    echo ""
    echo "============================================"
    echo -e "${YELLOW}$1${NC}"
    echo "============================================"
}

run_curl() {
    local response
    local http_code
    local tmpfile
    tmpfile=$(mktemp)

    http_code=$(curl -s -o "$tmpfile" -w "%{http_code}" "$@")
    response=$(cat "$tmpfile")
    rm -f "$tmpfile"

    echo -e "${CYAN}HTTP Status: $http_code${NC}"
    if echo "$response" | python3 -m json.tool 2>/dev/null; then
        :
    else
        echo "$response"
    fi
    echo ""
}

# ──────────────────────────────────────────────
# 1. Health Check (no auth required)
# ──────────────────────────────────────────────
print_header "1. Health Check"
run_curl -X GET "$BASE_URL/health"

# ──────────────────────────────────────────────
# 2. Test auth - should fail (no key)
# ──────────────────────────────────────────────
print_header "2. Auth Test - No API Key (expect 401/403)"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": "test_no_auth",
    "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400",
    "description": "Test dress",
    "color": "Red",
    "sizes": ["S", "M"]
  }'

# ──────────────────────────────────────────────
# 3. Test auth - should fail (wrong key)
# ──────────────────────────────────────────────
print_header "3. Auth Test - Wrong API Key (expect 403)"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: wrong-key-here" \
  -d '{
    "external_id": "test_wrong_auth",
    "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400",
    "description": "Test dress",
    "color": "Red",
    "sizes": ["S", "M"]
  }'

# ──────────────────────────────────────────────
# 4. Add Product 1 - Red Evening Dress
# ──────────────────────────────────────────────
print_header "4. Add Product 1 - Red Evening Dress"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "dress_001",
    "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400",
    "description": "Elegant red evening dress with flowing silhouette",
    "color": "Red",
    "sizes": ["S", "M", "L", "XL"]
  }'

# ──────────────────────────────────────────────
# 5. Add Product 2 - Blue Casual Dress
# ──────────────────────────────────────────────
print_header "5. Add Product 2 - Blue Casual Dress"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "dress_002",
    "image_url": "https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=400",
    "description": "Casual blue summer dress with floral pattern",
    "color": "Blue",
    "sizes": ["XS", "S", "M"]
  }'

# ──────────────────────────────────────────────
# 6. Add Product 3 - Black Formal Dress
# ──────────────────────────────────────────────
print_header "6. Add Product 3 - Black Formal Dress"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "dress_003",
    "image_url": "https://images.unsplash.com/photo-1566174053879-31528523f8ae?w=400",
    "description": "Classic black formal dress, knee length",
    "color": "Black",
    "sizes": ["S", "M", "L"]
  }'

# ──────────────────────────────────────────────
# 7. Duplicate Product Test (expect 409)
# ──────────────────────────────────────────────
print_header "7. Duplicate Product Test (expect 409)"
run_curl -X POST "$BASE_URL/api/products" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "external_id": "dress_001",
    "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400",
    "description": "Duplicate test",
    "color": "Red",
    "sizes": ["S"]
  }'

# ──────────────────────────────────────────────
# 8. Update Product - Change color/description
# ──────────────────────────────────────────────
print_header "8. Update Product dress_001 - Change description"
run_curl -X PUT "$BASE_URL/api/products/dress_001" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "description": "Stunning red evening gown with sequin details",
    "color": "Dark Red"
  }'

# ──────────────────────────────────────────────
# 9. Update non-existent product (expect 404)
# ──────────────────────────────────────────────
print_header "9. Update Non-Existent Product (expect 404)"
run_curl -X PUT "$BASE_URL/api/products/does_not_exist" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "description": "This should fail"
  }'

# ──────────────────────────────────────────────
# 10. Search - Find similar to a red dress
# ──────────────────────────────────────────────
print_header "10. Search - Similar to red dress image"
run_curl -X POST "$BASE_URL/api/search" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400",
    "user_id": "test_user_001"
  }'

# ──────────────────────────────────────────────
# 10b. CLIP text-to-image search (same pgvector pipeline as image search)
# ──────────────────────────────────────────────
print_header "10b. Text Search - CLIP natural language query"
run_curl -X POST "$BASE_URL/api/search/text" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "query": "elegant red evening dress",
    "user_id": "test_user_text_001"
  }'

# ──────────────────────────────────────────────
# 11. Search - Find similar to a different dress
# ──────────────────────────────────────────────
print_header "11. Search - Similar to blue/casual dress"
run_curl -X POST "$BASE_URL/api/search" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "image_url": "https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=400",
    "user_id": "test_user_002"
  }'

# ──────────────────────────────────────────────
# 12. Delete Product
# ──────────────────────────────────────────────
print_header "12. Delete Product dress_003"
run_curl -X DELETE "$BASE_URL/api/products/dress_003" \
  -H "X-API-Key: $API_KEY"

# ──────────────────────────────────────────────
# 13. Delete non-existent product (expect 404)
# ──────────────────────────────────────────────
print_header "13. Delete Non-Existent Product (expect 404)"
run_curl -X DELETE "$BASE_URL/api/products/does_not_exist" \
  -H "X-API-Key: $API_KEY"

# ──────────────────────────────────────────────
# 14. Search again after delete
# ──────────────────────────────────────────────
print_header "14. Search after delete (should have fewer results)"
run_curl -X POST "$BASE_URL/api/search" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "image_url": "https://images.unsplash.com/photo-1566174053879-31528523f8ae?w=400",
    "user_id": "test_user_003"
  }'

# ──────────────────────────────────────────────
# Cleanup
# ──────────────────────────────────────────────
print_header "CLEANUP - Delete remaining test products"
run_curl -X DELETE "$BASE_URL/api/products/dress_001" -H "X-API-Key: $API_KEY"
run_curl -X DELETE "$BASE_URL/api/products/dress_002" -H "X-API-Key: $API_KEY"

echo -e "${GREEN}All tests completed!${NC}"
