import math
import re
import tldextract
from urllib.parse import urlparse

class PhishingFeatureExtractor:
    def __init__(self):
        self.suspicious_keywords = [
            'login', 'signin', 'verify', 'account', 'update', 'banking', 'secure',
            'confirm', 'password', 'credential', 'paypal', 'amazon', 'google', 'apple'
        ]

    def entropy(self, s):
        p, lns = {}, len(s)
        if lns == 0:
            return 0
        for char in s:
            p[char] = p.get(char, 0) + 1
        return -sum(count/lns * math.log2(count/lns) for count in p.values())

    def extract_features(self, url):
        features = {}
        
        # Ensure scheme
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
            
        parsed = urlparse(url)
        extracted = tldextract.extract(url)
        domain = f"{extracted.domain}.{extracted.suffix}"
        
        # 1. Lexical Features
        features['url_length'] = len(url)
        features['domain_length'] = len(domain)
        features['is_https'] = 1 if parsed.scheme == 'https' else 0
        
        # 2. Count Features
        features['count_dots'] = url.count('.')
        features['count_hyphens'] = url.count('-')
        features['count_at'] = url.count('@')
        features['count_digits'] = sum(c.isdigit() for c in url)
        features['count_subdomains'] = len(extracted.subdomain.split('.')) if extracted.subdomain else 0
        
        # 3. Entropy (Randomness)
        features['url_entropy'] = self.entropy(url)
        features['domain_entropy'] = self.entropy(domain)
        
        # 4. Suspicious Patterns
        features['has_suspicious_keyword'] = 1 if any(w in url.lower() for w in self.suspicious_keywords) else 0
        features['has_ip_address'] = 1 if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url) else 0
        
        return features

    def get_feature_vector(self, url):
        """Returns ordered list of feature values for model prediction"""
        f = self.extract_features(url)
        # Order must match training
        return [
            f['url_length'], f['domain_length'], f['is_https'],
            f['count_dots'], f['count_hyphens'], f['count_at'],
            f['count_digits'], f['count_subdomains'],
            f['url_entropy'], f['domain_entropy'],
            f['has_suspicious_keyword'], f['has_ip_address']
        ]
