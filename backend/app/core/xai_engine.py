import numpy as np
from .shap_engine import SHAPEngine

class ExplainEngine:
    """
    Unified Explainable AI (XAI) engine for real-time cybersecurity threat analysis.
    Designed for sub-5ms inference performance for heuristics, with SHAP escalation.
    """
    def __init__(self):
        self.shap_engine = SHAPEngine(background_size=100)

    @staticmethod
    def explain_tree_model(model, feature_names, input_vector):
        """
        Explain predictions for tree-based models (Random Forest, XGBoost, LightGBM).
        Heuristic: Global Importance Weighted by Local Input Strength.
        """
        try:
            importances = model.feature_importances_
            
            # Ensure input_vector is a 1D array
            val = np.array(input_vector).flatten()
            
            # Simple heuristic: Impact = Global Importance * Absolute Value (if numeric)
            # or just Global Importance if we want to show why the model is sensitive here.
            # Here we follow the SOC requirement for "Why was this flagged?"
            impacts = importances * (np.abs(val) + 1e-9) 
            
            # Normalize for percentage-like display
            total_impact = np.sum(impacts) if np.sum(impacts) > 0 else 1
            norm_impacts = impacts / total_impact

            indices = np.argsort(norm_impacts)[::-1][:5]
            
            top_features = [
                {"feature": str(feature_names[i]), "impact": float(norm_impacts[i])}
                for i in indices
            ]

            return {
                "reason": f"Top indicator detected in {feature_names[indices[0]]}",
                "top_features": top_features
            }
        except Exception as e:
            return {"reason": "Explanation unavailable", "top_features": []}

    @staticmethod
    def explain_linear_model(model, feature_names, input_vector):
        """
        Explain predictions for linear models (Logistic Regression).
        Logic: Coefficient * Input Value.
        """
        try:
            # coef_ is (n_classes, n_features) for binary it's (1, n_features)
            coefs = model.coef_[0]
            val = np.array(input_vector).flatten()
            
            impacts = coefs * val
            abs_impacts = np.abs(impacts)
            
            indices = np.argsort(abs_impacts)[::-1][:5]
            
            top_features = []
            for i in indices:
                top_features.append({
                    "feature": str(feature_names[i]),
                    "impact": float(abs_impacts[i] / (np.sum(abs_impacts) + 1e-9))
                })

            return {
                "reason": "Linear pattern match found",
                "top_features": top_features
            }
        except Exception as e:
            return {"reason": "Explanation unavailable", "top_features": []}

    @staticmethod
    def explain_autoencoder(autoencoder, input_vector, reconstructed_vector):
        """
        Explain Zero-Day detection (Autoencoder).
        Logic: Reconstruction Error per feature.
        """
        try:
            # Flatten to ensure 1D
            orig = np.array(input_vector).flatten()
            recon = np.array(reconstructed_vector).flatten()
            
            # Mean Squared Error per feature
            sq_errors = (orig - recon)**2
            total_error = np.sum(sq_errors) if np.sum(sq_errors) > 0 else 1
            
            # Feature names might not be available for the AE input index
            # If so, we use Generic labels or assume the original feature order
            indices = np.argsort(sq_errors)[::-1][:5]
            
            top_features = [
                {"feature": f"Feature_Index_{i}", "impact": float(sq_errors[i] / total_error)}
                for i in indices
            ]

            return {
                "reason": "High reconstruction variance in specific dimensions",
                "top_features": top_features
            }
        except Exception as e:
            return {"reason": "Anomaly explanation failed", "top_features": []}

    def explain(self, model, feature_names, input_vector, reconstructed_vector=None):
        """
        Unified router for fast heuristic explanation calls.
        Labeled as 'FAST' provenance.
        """
        result = {"type": "FAST", "top_features": [], "reason": "Unknown"}
        
        # 1. Check for Autoencoder
        if reconstructed_vector is not None:
            result.update(self.explain_autoencoder(model, input_vector, reconstructed_vector))
        
        # 2. Check for Linear
        elif hasattr(model, 'coef_'):
            result.update(self.explain_linear_model(model, feature_names, input_vector))
        
        # 3. Check for Tree-based
        elif hasattr(model, 'feature_importances_'):
            result.update(self.explain_tree_model(model, feature_names, input_vector))
        else:
            result["reason"] = "Model type not supported for automated XAI"
            
        return result

    def deep_explain(self, model, feature_names, input_vector):
        """
        Deep explanation using SHAP (FORENSIC Phase).
        Ensures sample size >= 100 for statistical validity.
        """
        result = self.shap_engine.explain(model, feature_names, input_vector)
        
        if result["status"] == "SUCCESS":
            return {
                "type": "FORENSIC",
                "tag": result["tag"],
                "top_features": result["top_features"],
                "base_value": result["base_value"],
                "sample_size_info": result["sample_size"]
            }
        else:
            return {"type": "SHAP_FAILED", "error": result.get("error", "Unknown error")}
