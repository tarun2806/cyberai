import pefile
import math
import hashlib

class MalwareFeatureExtractor:
    def __init__(self):
        # API calls commonly used by malware for injection/packing
        self.suspicious_imports = {
            'kernel32.dll': ['VirtualAlloc', 'WriteProcessMemory', 'CreateRemoteThread', 'GetProcAddress', 'LoadLibraryA'],
            'user32.dll': ['SetWindowsHookExA', 'GetAsyncKeyState'],
            'advapi32.dll': ['RegSetValueExA', 'CryptDecrypt'],
            'urlmon.dll': ['URLDownloadToFileA'],
            'ws2_32.dll': ['socket', 'connect', 'send']
        }

    def _calculate_entropy(self, data):
        if not data:
            return 0
        entropy = 0
        for x in range(256):
            p_x = float(data.count(x)) / len(data)
            if p_x > 0:
                entropy += - p_x * math.log(p_x, 2)
        return entropy

    def extract_from_file(self, file_path):
        """Analyze a real file on disk"""
        try:
            pe = pefile.PE(file_path)
            return self._extract_from_pe_object(pe)
        except Exception as e:
            # If not a valid PE, return empty/error features
            print(f"Error parsing PE: {e}")
            return None

    def _extract_from_pe_object(self, pe):
        features = {}
        
        # 1. Header Information
        features['Machine'] = pe.FILE_HEADER.Machine
        features['SizeOfOptionalHeader'] = pe.FILE_HEADER.SizeOfOptionalHeader
        features['Characteristics'] = pe.FILE_HEADER.Characteristics
        features['MajorLinkerVersion'] = pe.OPTIONAL_HEADER.MajorLinkerVersion
        features['SizeOfCode'] = pe.OPTIONAL_HEADER.SizeOfCode
        features['SizeOfInitializedData'] = pe.OPTIONAL_HEADER.SizeOfInitializedData
        features['AddressOfEntryPoint'] = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        
        # 2. Section Analysis
        features['SectionMaxEntropy'] = 0
        features['SectionMinEntropy'] = 8
        features['SectionCount'] = len(pe.sections)
        
        entropies = []
        for section in pe.sections:
            try:
                entropy = section.get_entropy()
                entropies.append(entropy)
            except:
                pass
                
        if entropies:
            features['SectionMaxEntropy'] = max(entropies)
            features['SectionMinEntropy'] = min(entropies)
            features['SectionMeanEntropy'] = sum(entropies) / len(entropies)
        else:
            features['SectionMaxEntropy'] = 0
            features['SectionMeanEntropy'] = 0
            
        # 3. Import Analysis
        suspicious_count = 0
        total_imports = 0
        
        if hasattr(pe, 'DIRECTORY_ENTRY_IMPORT'):
            for entry in pe.DIRECTORY_ENTRY_IMPORT:
                dll_name = entry.dll.decode('utf-8').lower() if entry.dll else ''
                for imp in entry.imports:
                    total_imports += 1
                    func_name = imp.name.decode('utf-8') if imp.name else ''
                    
                    # Check known suspicious map
                    if dll_name in self.suspicious_imports:
                        if any(s in func_name for s in self.suspicious_imports[dll_name]):
                            suspicious_count += 1
                            
        features['SuspiciousImportCount'] = suspicious_count
        features['TotalImportCount'] = total_imports
        features['ImportRatio'] = suspicious_count / total_imports if total_imports > 0 else 0
        
        return features

    def get_feature_vector(self, features_dict):
        """Convert dict to list for model"""
        if not features_dict:
            return [0] * 10 # Empty fallback
            
        return [
            features_dict.get('Machine', 332), # 332 = x86
            features_dict.get('SizeOfCode', 0),
            features_dict.get('SizeOfInitializedData', 0),
            features_dict.get('AddressOfEntryPoint', 0),
            features_dict.get('SectionCount', 0),
            features_dict.get('SectionMaxEntropy', 0),
            features_dict.get('SectionMeanEntropy', 0),
            features_dict.get('SuspiciousImportCount', 0),
            features_dict.get('TotalImportCount', 0),
            features_dict.get('ImportRatio', 0)
        ]
