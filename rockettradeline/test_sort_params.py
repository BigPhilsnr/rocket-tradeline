#!/usr/bin/env python3
"""
Test script to verify sort parameter functionality across all paginated API endpoints
"""
import frappe
from frappe import _

def test_sort_params():
    """Test sort parameter across all paginated endpoints"""
    
    print("\n" + "="*80)
    print("TESTING SORT PARAMETERS FOR PAGINATED API ENDPOINTS")
    print("="*80)
    
    results = {
        "passed": [],
        "failed": [],
        "skipped": []
    }
    
    # Test 1: Client Tradelines
    print("\n1. Testing client_tradelines.get_client_tradelines...")
    try:
        from rockettradeline.api.client_tradelines import get_client_tradelines
        
        # Test default sort
        result1 = get_client_tradelines(limit=5, start=0, sort=None)
        assert result1.get("success") == True, "Default sort failed"
        
        # Test custom sorts
        result2 = get_client_tradelines(limit=5, start=0, sort="modified desc")
        assert result2.get("success") == True, "modified desc sort failed"
        
        result3 = get_client_tradelines(limit=5, start=0, sort="creation asc")
        assert result3.get("success") == True, "creation asc sort failed"
        
        print("   ✓ PASSED: get_client_tradelines")
        results["passed"].append("get_client_tradelines")
    except Exception as e:
        print(f"   ✗ FAILED: get_client_tradelines - {str(e)}")
        results["failed"].append(f"get_client_tradelines: {str(e)}")
    
    # Test 2: My Client Tradelines
    print("\n2. Testing client_tradelines.get_my_client_tradelines...")
    try:
        from rockettradeline.api.client_tradelines import get_my_client_tradelines
        
        result1 = get_my_client_tradelines(limit=5, start=0, sort=None)
        result2 = get_my_client_tradelines(limit=5, start=0, sort="modified asc")
        
        print("   ✓ PASSED: get_my_client_tradelines")
        results["passed"].append("get_my_client_tradelines")
    except Exception as e:
        print(f"   ✗ FAILED: get_my_client_tradelines - {str(e)}")
        results["failed"].append(f"get_my_client_tradelines: {str(e)}")
    
    # Test 3: Client Tradelines for Sellers
    print("\n3. Testing client_tradelines.get_client_tradelines_for_sellers...")
    try:
        from rockettradeline.api.client_tradelines import get_client_tradelines_for_sellers
        
        result1 = get_client_tradelines_for_sellers(limit=5, start=0, sort=None)
        result2 = get_client_tradelines_for_sellers(limit=5, start=0, sort="creation desc")
        
        print("   ✓ PASSED: get_client_tradelines_for_sellers")
        results["passed"].append("get_client_tradelines_for_sellers")
    except Exception as e:
        print(f"   ✗ FAILED: get_client_tradelines_for_sellers - {str(e)}")
        results["failed"].append(f"get_client_tradelines_for_sellers: {str(e)}")
    
    # Test 4: Tradelines
    print("\n4. Testing tradeline.get_tradelines...")
    try:
        from rockettradeline.api.tradeline import get_tradelines
        
        result1 = get_tradelines(limit=5, start=0, sort=None)
        assert result1.get("success") == True, "Default sort failed"
        
        result2 = get_tradelines(limit=5, start=0, sort="price desc")
        assert result2.get("success") == True, "price desc sort failed"
        
        result3 = get_tradelines(limit=5, start=0, sort="bank asc")
        assert result3.get("success") == True, "bank asc sort failed"
        
        print("   ✓ PASSED: get_tradelines")
        results["passed"].append("get_tradelines")
    except Exception as e:
        print(f"   ✗ FAILED: get_tradelines - {str(e)}")
        results["failed"].append(f"get_tradelines: {str(e)}")
    
    # Test 5: Tradelines Admin
    print("\n5. Testing tradeline.get_tradelines_admin...")
    try:
        from rockettradeline.api.tradeline import get_tradelines_admin
        
        result1 = get_tradelines_admin(limit=5, start=0, sort=None)
        result2 = get_tradelines_admin(limit=5, start=0, sort="credit_limit desc")
        
        print("   ✓ PASSED: get_tradelines_admin")
        results["passed"].append("get_tradelines_admin")
    except Exception as e:
        print(f"   ✗ FAILED: get_tradelines_admin - {str(e)}")
        results["failed"].append(f"get_tradelines_admin: {str(e)}")
    
    # Test 6: Seller Tradelines
    print("\n6. Testing tradeline.get_seller_tradelines...")
    try:
        from rockettradeline.api.tradeline import get_seller_tradelines
        
        result1 = get_seller_tradelines(limit=5, start=0, sort=None)
        result2 = get_seller_tradelines(limit=5, start=0, sort="price asc")
        
        print("   ✓ PASSED: get_seller_tradelines")
        results["passed"].append("get_seller_tradelines")
    except Exception as e:
        print(f"   ✗ FAILED: get_seller_tradelines - {str(e)}")
        results["failed"].append(f"get_seller_tradelines: {str(e)}")
    
    # Test 7: Banks
    print("\n7. Testing tradeline.get_banks...")
    try:
        from rockettradeline.api.tradeline import get_banks
        
        result1 = get_banks(limit=10, start=0, sort=None)
        assert result1.get("success") == True, "Default sort failed"
        
        result2 = get_banks(limit=10, start=0, sort="bank_name asc")
        assert result2.get("success") == True, "bank_name asc sort failed"
        
        result3 = get_banks(limit=10, start=0, sort="creation desc")
        assert result3.get("success") == True, "creation desc sort failed"
        
        print("   ✓ PASSED: get_banks")
        results["passed"].append("get_banks")
    except Exception as e:
        print(f"   ✗ FAILED: get_banks - {str(e)}")
        results["failed"].append(f"get_banks: {str(e)}")
    
    # Test 8: Carts
    print("\n8. Testing cart.get_carts...")
    try:
        from rockettradeline.api.cart import get_carts
        
        result1 = get_carts(limit=5, start=0, sort=None)
        result2 = get_carts(limit=5, start=0, sort="total_amount desc")
        
        print("   ✓ PASSED: get_carts")
        results["passed"].append("get_carts")
    except Exception as e:
        print(f"   ✗ FAILED: get_carts - {str(e)}")
        results["failed"].append(f"get_carts: {str(e)}")
    
    # Test 9: Cart History
    print("\n9. Testing cart.get_cart_history...")
    try:
        from rockettradeline.api.cart import get_cart_history
        
        result1 = get_cart_history(limit=5, start=0, sort=None)
        result2 = get_cart_history(limit=5, start=0, sort="modified desc")
        
        print("   ✓ PASSED: get_cart_history")
        results["passed"].append("get_cart_history")
    except Exception as e:
        print(f"   ✗ FAILED: get_cart_history - {str(e)}")
        results["failed"].append(f"get_cart_history: {str(e)}")
    
    # Test 10: Customers
    print("\n10. Testing customers.get_customers...")
    try:
        from rockettradeline.api.customers import get_customers
        
        result1 = get_customers(limit=5, start=0, sort=None)
        result2 = get_customers(limit=5, start=0, sort="customer_name asc")
        
        print("   ✓ PASSED: get_customers")
        results["passed"].append("get_customers")
    except Exception as e:
        print(f"   ✗ FAILED: get_customers - {str(e)}")
        results["failed"].append(f"get_customers: {str(e)}")
    
    # Test 11: Manual Payment Requests
    print("\n11. Testing payment.get_manual_payment_requests...")
    try:
        from rockettradeline.api.payment import get_manual_payment_requests
        
        result1 = get_manual_payment_requests(limit=5, start=0, sort=None)
        result2 = get_manual_payment_requests(limit=5, start=0, sort="total_amount desc")
        
        print("   ✓ PASSED: get_manual_payment_requests")
        results["passed"].append("get_manual_payment_requests")
    except Exception as e:
        print(f"   ✗ FAILED: get_manual_payment_requests - {str(e)}")
        results["failed"].append(f"get_manual_payment_requests: {str(e)}")
    
    # Test 12: My Manual Payments
    print("\n12. Testing payment.get_my_manual_payments...")
    try:
        from rockettradeline.api.payment import get_my_manual_payments
        
        result1 = get_my_manual_payments(limit=5, start=0, sort=None)
        result2 = get_my_manual_payments(limit=5, start=0, sort="created_at asc")
        
        print("   ✓ PASSED: get_my_manual_payments")
        results["passed"].append("get_my_manual_payments")
    except Exception as e:
        print(f"   ✗ FAILED: get_my_manual_payments - {str(e)}")
        results["failed"].append(f"get_my_manual_payments: {str(e)}")
    
    # Test 13: Feedback Submissions
    print("\n13. Testing feedback.get_feedback_submissions...")
    try:
        from rockettradeline.api.feedback import get_feedback_submissions
        
        result1 = get_feedback_submissions(limit=5, start=0, sort=None)
        result2 = get_feedback_submissions(limit=5, start=0, sort="submission_date desc")
        
        print("   ✓ PASSED: get_feedback_submissions")
        results["passed"].append("get_feedback_submissions")
    except Exception as e:
        print(f"   ✗ FAILED: get_feedback_submissions - {str(e)}")
        results["failed"].append(f"get_feedback_submissions: {str(e)}")
    
    # Test 14: Newsletter Subscribers
    print("\n14. Testing marketing.get_newsletter_subscribers...")
    try:
        from rockettradeline.api.marketing import get_newsletter_subscribers
        
        result1 = get_newsletter_subscribers(limit=5, start=0, sort=None)
        result2 = get_newsletter_subscribers(limit=5, start=0, sort="creation asc")
        
        print("   ✓ PASSED: get_newsletter_subscribers")
        results["passed"].append("get_newsletter_subscribers")
    except Exception as e:
        print(f"   ✗ FAILED: get_newsletter_subscribers - {str(e)}")
        results["failed"].append(f"get_newsletter_subscribers: {str(e)}")
    
    # Test 15: FAQs
    print("\n15. Testing website.get_faqs...")
    try:
        from rockettradeline.api.website import get_faqs
        
        result1 = get_faqs(limit=5, start=0, sort=None)
        assert result1.get("success") == True, "Default sort failed"
        
        result2 = get_faqs(limit=5, start=0, sort="question asc")
        assert result2.get("success") == True, "question asc sort failed"
        
        result3 = get_faqs(limit=5, start=0, sort="creation desc")
        assert result3.get("success") == True, "creation desc sort failed"
        
        print("   ✓ PASSED: get_faqs")
        results["passed"].append("get_faqs")
    except Exception as e:
        print(f"   ✗ FAILED: get_faqs - {str(e)}")
        results["failed"].append(f"get_faqs: {str(e)}")
    
    # Test 16: Testimonials
    print("\n16. Testing website.get_testimonials...")
    try:
        from rockettradeline.api.website import get_testimonials
        
        result1 = get_testimonials(limit=5, start=0, sort=None)
        assert result1.get("success") == True, "Default sort failed"
        
        result2 = get_testimonials(limit=5, start=0, sort="rating desc")
        assert result2.get("success") == True, "rating desc sort failed"
        
        result3 = get_testimonials(limit=5, start=0, sort="customer_name asc")
        assert result3.get("success") == True, "customer_name asc sort failed"
        
        print("   ✓ PASSED: get_testimonials")
        results["passed"].append("get_testimonials")
    except Exception as e:
        print(f"   ✗ FAILED: get_testimonials - {str(e)}")
        results["failed"].append(f"get_testimonials: {str(e)}")
    
    # Test 17: Users
    print("\n17. Testing auth.get_users...")
    try:
        from rockettradeline.api.auth import get_users
        
        result1 = get_users(limit=5, start=0, sort=None)
        result2 = get_users(limit=5, start=0, sort="full_name asc")
        
        print("   ✓ PASSED: get_users")
        results["passed"].append("get_users")
    except Exception as e:
        print(f"   ✗ FAILED: get_users - {str(e)}")
        results["failed"].append(f"get_users: {str(e)}")
    
    # Test 18: Broker Customers
    print("\n18. Testing auth.get_broker_customers...")
    try:
        from rockettradeline.api.auth import get_broker_customers
        
        result1 = get_broker_customers(limit=5, start=0, sort=None)
        result2 = get_broker_customers(limit=5, start=0, sort="customer_name desc")
        
        print("   ✓ PASSED: get_broker_customers")
        results["passed"].append("get_broker_customers")
    except Exception as e:
        print(f"   ✗ FAILED: get_broker_customers - {str(e)}")
        results["failed"].append(f"get_broker_customers: {str(e)}")
    
    # Test 19: Notifications
    print("\n19. Testing notifications.get_notifications...")
    try:
        from rockettradeline.api.notifications import get_notifications
        
        result1 = get_notifications(limit=5, start=0, sort=None)
        result2 = get_notifications(limit=5, start=0, sort="modified desc")
        
        print("   ✓ PASSED: get_notifications")
        results["passed"].append("get_notifications")
    except Exception as e:
        print(f"   ✗ FAILED: get_notifications - {str(e)}")
        results["failed"].append(f"get_notifications: {str(e)}")
    
    # Print Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total Tests: {len(results['passed']) + len(results['failed']) + len(results['skipped'])}")
    print(f"✓ Passed: {len(results['passed'])}")
    print(f"✗ Failed: {len(results['failed'])}")
    print(f"⊘ Skipped: {len(results['skipped'])}")
    
    if results["passed"]:
        print("\nPassed Tests:")
        for test in results["passed"]:
            print(f"  ✓ {test}")
    
    if results["failed"]:
        print("\nFailed Tests:")
        for test in results["failed"]:
            print(f"  ✗ {test}")
    
    if results["skipped"]:
        print("\nSkipped Tests:")
        for test in results["skipped"]:
            print(f"  ⊘ {test}")
    
    print("\n" + "="*80)
    
    return results

if __name__ == "__main__":
    test_sort_params()
