import os
import joblib
import logging
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ModelLoader")

class ModelLoader:
    """
    Singleton class to load and hold all ML models and scalers from the artifacts directory.
    Artifacts are organized by threat type (network, phishing, malware) and utilities (scalers).
    
    Phase 4A: Integrates SHA-256 artifact integrity verification before unpickling.
    """
    _instance = None
    _instance_lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super(ModelLoader, cls).__new__(cls)
                    cls._instance.models = {}
                    cls._instance._verification_report = None
                    cls._instance._load_all()
        return cls._instance

    def _load_all(self):
        # Determine the project root more robustly
        current_dir = os.path.dirname(os.path.abspath(__file__))
        root = os.path.dirname(os.path.dirname(current_dir))
        artifacts_dir = os.path.join(root, "artifacts")

        # Phase 4A: Load artifact integrity manifest
        from .config.settings import settings
        from .core.artifact_verifier import get_manifest_checksums, verify_artifact
        
        manifest_path = os.path.join(artifacts_dir, "artifacts_manifest.json")
        checksums = get_manifest_checksums(manifest_path)
        enforce_verification = settings.is_production and settings.VERIFY_ARTIFACTS
        
        if checksums:
            logger.info(f"[*] Artifact manifest loaded: {len(checksums)} entries")
        elif settings.VERIFY_ARTIFACTS:
            if enforce_verification:
                logger.error("[!] CRITICAL: No artifact manifest found and VERIFY_ARTIFACTS=true in production")
            else:
                logger.warning("[*] No artifact manifest found — verification disabled")

        # Map of (friendly_name, subfolder, file_name)
        artifact_map = {
            "network_cicids": ("network", "network_cicids_baseline.pkl"),
            "network_lightgbm_v2": ("network", "network_lightgbm_v2.pkl"),
            "network_xgboost_v2": ("network", "network_xgboost_v2.pkl"),
            "network_isolation_forest_v2": ("network", "network_isolation_forest_v2.pkl"),
            # --- Phase 3E.1 REPAIR (2026-08-12) ---
            "network_isolation_forest_2026_08_12": ("network", "network_isolation_forest_2026_08_12.pkl"),
            "network_ctu13": ("network", "network_ctu13_baseline.pkl"),
            "network_unsw": ("network", "network_unsw_baseline.pkl"),
            "zeroday_autoencoder": ("network", "zeroday_autoencoder.pkl"),
            "zeroday_isolation_forest_v2": ("network", "zeroday_isolation_forest_v2.pkl"),
            
            "phishing_url": ("phishing", "phishing_url_baseline.pkl"),
            "phishing_url_v2": ("phishing", "phishing_url_xgboost_v2.pkl"),
            "phishing_url_logistic": ("phishing", "phishing_url_logistic_v2.pkl"),
            "phishing_email": ("phishing", "phishing_email_baseline.pkl"),
            "phishing_email_v2": ("phishing", "phishing_email_logistic_v2.pkl"),
            "phishing_email_distilbert_v2": ("phishing", "phishing_email_distilbert_v2"),
            
            # Malware — LEGACY (invalid baseline, kept for rollback + provenance)
            "malware_ember": ("malware", "malware_ember_baseline.pkl"),
            "malware_xgboost_v2": ("malware", "malware_xgboost_v2.pkl"),
            # Malware — CANDIDATE → PROMOTED TO PRODUCTION (Phase 3B.2Q, 2026-08-11)
            #   Validated: 2-class EMBER-2018 100k stratified / LightGBM /
            #   Test F1(malware)=0.9449 / Test Recall(malware)=0.9445 /
            #   ROC-AUC=0.9886 / 26 passed, 0 failed pytest regression /
            #   feature contract 2381 matches runtime 1:1 /
            #   StandardScaler fit on TRAIN only (no leakage).
            "malware_lightgbm_2026_08": ("malware", "malware_lightgbm_2026_08.pkl"),
            
            "phishing_url_scaler_v2": ("scalers", "phishing_url_scaler_v2.pkl"),
            "phishing_email_tfidf_v2": ("scalers", "phishing_email_tfidf_v2.pkl"),
            # Malware scalers — legacy + promoted candidate
            "malware_scaler_v2": ("scalers", "malware_scaler_v2.pkl"),
            "malware_scaler_2026_08": ("scalers", "malware_scaler_2026_08.pkl"),
            "network_scaler_v2": ("scalers", "network_scaler_v2.pkl"),
            # --- Phase 3E.1 REPAIR (2026-08-12) ---
            "network_scaler_2026_08_12": ("scalers", "network_scaler_2026_08_12.pkl"),
            "zeroday_scaler_v2": ("scalers", "zeroday_scaler_v2.pkl"),
        }

        logger.info(f"[*] Loading intelligence artifacts from: {artifacts_dir}")
        for name, info in artifact_map.items():
            subfolder, filename = info
            path = os.path.join(artifacts_dir, subfolder, filename)
            if os.path.exists(path):
                try:
                    if os.path.isdir(path) and "distilbert" in name:
                        try:
                            from transformers import pipeline
                            self.models[name] = pipeline("text-classification", model=path, tokenizer=path)
                            logger.info(f"    [+] Successfully loaded DistilBERT pipeline {name}")
                        except ImportError:
                            logger.warning(f"    [-] Could not load {name}: Transformers/Torch not installed")
                    elif filename.endswith(".h5"):
                        try:
                            from tensorflow.keras.models import load_model
                            self.models[name] = load_model(path)
                            logger.info(f"    [+] Successfully loaded Keras model {name}")
                        except ImportError:
                            logger.warning(f"    [-] Could not load {name}: TensorFlow/Keras not installed")
                    else:
                        # Phase 4A: Verify artifact integrity before unpickling
                        manifest_key = os.path.join(subfolder, filename)
                        expected_sha = checksums.get(manifest_key)
                        
                        if expected_sha:
                            result = verify_artifact(path, expected_sha)
                            if result.verified:
                                logger.info(f"    [✓] Integrity verified: {name}")
                            else:
                                if enforce_verification:
                                    logger.error(
                                        f"    [✗] INTEGRITY FAILURE — REJECTING {name}: {result.error}"
                                    )
                                    continue  # Skip loading this artifact
                                else:
                                    logger.warning(
                                        f"    [⚠] Integrity check failed (dev mode, loading anyway): "
                                        f"{name}: {result.error}"
                                    )
                        elif enforce_verification:
                            logger.warning(f"    [⚠] No manifest entry for {name} — skipping in production")
                            continue
                        
                        self.models[name] = joblib.load(path)
                        logger.info(f"    [+] Successfully loaded {name}")
                except Exception as e:
                    logger.error(f"    [CRITICAL] Fail-Suspicious: Error loading artifact {name}: {e}")
                    # In a production environment, we could trigger a system alert here
            else:
                logger.warning(f"    [-] Artifact {name} not found at {path}")

    def get_model(self, name, try_v2=False):
        """
        Retrieves a model by name. If try_v2 is True, it attempts to load
        the version with '_v2' suffix first before falling back to the base name.
        """
        if try_v2 and not name.endswith("_v2"):
            v2_name = f"{name}_v2"
            if v2_name in self.models:
                return self.models[v2_name]
        
        # Direct lookup or fallback
        model = self.models.get(name)
        if not model and "_v2" in name:
            # Try falling back to V1 if requesting V2 specifically
            v1_name = name.replace("_v2", "")
            model = self.models.get(v1_name)
            if model:
                logger.info(f"    [Fallback] Model {name} not found, using V1 version: {v1_name}")
        
        if not model:
            logger.error(f"[Fail-Suspicious] CRITICAL: Model artifact '{name}' not found. System will default to SUSPICIOUS (0.5).")
        
        return model
