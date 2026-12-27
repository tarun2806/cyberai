import re
from urllib.parse import urlparse

def extract_phishing_features(url: str):
    """
    Extracts 19 URL-based features for the Phishing MLP model.
    Must match the order and logic used in training.
    """
    
    # Ensure URL has scheme
    if not url.startswith("http"):
        url = "http://" + url
        
    parsed = urlparse(url)
    hostname = parsed.hostname if parsed.hostname else ""
    path = parsed.path
    query = parsed.query
    
    features = []
    
    # 1. NumDots
    features.append(url.count('.'))
    
    # 2. UrlLength
    features.append(len(url))
    
    # 3. NumDash
    features.append(url.count('-'))
    
    # 4. NumDashInHostname
    features.append(hostname.count('-'))
    
    # 5. AtSymbol
    features.append(url.count('@'))
    
    # 6. TildeSymbol
    features.append(url.count('~'))
    
    # 7. NumUnderscore
    features.append(url.count('_'))
    
    # 8. NumPercent
    features.append(url.count('%'))
    
    # 9. NumQueryComponents (split by & or ?) - simplified to count & + 1 if query exists
    features.append(len(query.split('&')) if query else 0)
    
    # 10. NumAmpersand
    features.append(url.count('&'))
    
    # 11. NumHash
    features.append(url.count('#'))
    
    # 12. NumNumericChars
    features.append(sum(c.isdigit() for c in url))
    
    # 13. NoHttps (1 if NOT https)
    features.append(1 if parsed.scheme != 'https' else 0)
    
    # 14. IpAddress (1 if hostname is IP)
    # Generic regex for IP address
    ip_pattern = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$')
    features.append(1 if ip_pattern.match(hostname) else 0)
    
    # 15. HostnameLength
    features.append(len(hostname))
    
    # 16. PathLength
    features.append(len(path))
    
    # 17. QueryLength
    features.append(len(query))
    
    # 18. DoubleSlashInPath
    features.append(1 if '//' in path else 0)
    
    # 19. NumSensitiveWords
    sensitive_words = [
        'secure', 'account', 'webscr', 'login', 'ebayisapi', 'signin', 
        'banking', 'confirm', 'blog', 'sysadmin', 'administrator', 
        'password', 'verify', 'security', 'update', 'support'
    ]
    features.append(sum(1 for word in sensitive_words if word in url.lower()))
    
    return features
