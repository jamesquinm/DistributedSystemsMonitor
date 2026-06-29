def test_admin_access(client, app):
    """Admins should be able to trigger data collection."""
    with client.session_transaction() as sess:
        sess['_user_id'] = '1'  # admin_test is ID 1
        
    response = client.post('/api/trigger-collection')
    # Should not get 403 Forbidden
    assert response.status_code in [200, 302] 

def test_user_rejected_access(client, app):
    """Normal users should get a 403 Forbidden on Admin endpoints."""
    with client.session_transaction() as sess:
        sess['_user_id'] = '2'  # user_test is ID 2
        
    response = client.post('/api/trigger-collection')
    # Depending on your exact RBAC implementation, this might be 403 or redirect
    assert response.status_code in [403, 302]
