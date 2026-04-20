"""
Phase 2: Cost Estimation
Generate repair cost estimates using IRC standards and rate schedules.
Supports both fallback (rule-based) and LLM-based estimation via OpenRouter.
"""

import json
import sys
import os
import requests
from pathlib import Path
from typing import Dict, List

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))


class CostEstimator:
    """
    Estimates repair costs for road defects using IRC standards and rate schedules.
    """
    
    # Simplified fallback rates (₹/m²) when no LLM is used
    FALLBACK_RATES = {
        'pothole': {
            'low': 1500,      # <0.5 m²
            'medium': 2500,   # 0.5-2.0 m²
            'high': 4000      # >2.0 m²
        },
        'alligator_crack': {
            'low': 800,
            'medium': 1500,
            'high': 2500
        },
        'longitudinal_crack': {
            'low': 500,
            'medium': 1000,
            'high': 1500
        },
        'lateral_crack': {
            'low': 500,
            'medium': 1000,
            'high': 1500
        },
        'raveling': {
            'low': 400,
            'medium': 800,
            'high': 1200
        }
    }
    
    def __init__(self, use_llm: bool = False, api_key: str = None):
        """
        Initialize cost estimator.
        
        Args:
            use_llm: Whether to use OpenRouter API (requires api_key)
            api_key: OpenRouter API key
        """
        self.use_llm = use_llm
        self.api_key = api_key or os.environ.get('OPENROUTER_API_KEY')
        self.llm_provider = 'openrouter'
    
    def estimate_repair_cost(self, defect: Dict) -> Dict:
        """
        Estimate repair cost for a single defect.
        
        Args:
            defect: Defect dict with class, area_sqm, etc.
        
        Returns:
            Dict with repair estimate and BoQ
        """
        defect_type = defect.get('class', 'unknown')
        area_sqm = defect.get('area_sqm', 0)
        
        if self.use_llm and self.api_key:
            return self._estimate_with_llm(defect_type, area_sqm)
        else:
            return self._estimate_with_fallback(defect_type, area_sqm)
    
    def _estimate_with_fallback(self, defect_type: str, area_sqm: float) -> Dict:
        """
        Fallback rule-based cost estimation.
        """
        # Determine severity
        if area_sqm < 0.5:
            severity = 'low'
        elif area_sqm < 2.0:
            severity = 'medium'
        else:
            severity = 'high'
        
        # Get base rate
        rates = self.FALLBACK_RATES.get(defect_type, self.FALLBACK_RATES['pothole'])
        base_rate = rates.get(severity, rates['medium'])
        
        # Calculate total cost
        total_cost = base_rate * area_sqm
        
        return {
            'defect_type': defect_type,
            'area_sqm': area_sqm,
            'severity': severity,
            'base_rate_per_sqm': base_rate,
            'total_cost': round(total_cost, 2),
            'currency': '₹',
            'method': 'fallback_rule_based',
            'boq': {
                'items': [
                    {
                        'description': f'{defect_type.replace("_", " ").title()} Repair',
                        'quantity': area_sqm,
                        'unit': 'm²',
                        'rate': base_rate,
                        'amount': round(base_rate * area_sqm, 2)
                    }
                ],
                'labor_percentage': 20,
                'overhead_percentage': 10
            },
            'success': True
        }
    
    def _estimate_with_llm(self, defect_type: str, area_sqm: float) -> Dict:
        """
        Cost estimation using OpenRouter LLM.
        """
        if not self.api_key:
            return self._estimate_with_fallback(defect_type, area_sqm)
        
        prompt = f"""You are a road maintenance cost estimator for Indian roads. Estimate the repair cost for:

Defect Type: {defect_type}
Affected Area: {area_sqm} m²

Provide:
1. Recommended repair method (from IRC:81)
2. Materials needed with quantities
3. Labor estimate
4. Total cost in INR (use rate ~1500-4000 per m² as baseline)

Format response as JSON with fields:
{{
  "repair_method": "description",
  "materials": [
    {{"item": "name", "quantity": 10, "unit": "m²", "rate": 1500, "amount": 15000}}
  ],
  "labor": {{"person_days": 2, "rate_per_day": 500, "amount": 1000}},
  "total_cost": 16000
}}"""
        
        try:
            # Call OpenRouter API
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/roadvision/cost-estimator",
                "X-Title": "RoadVision Cost Estimator"
            }
            
            data = {
                "model": "openai/gpt-4o-mini",
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code != 200:
                print(f"OpenRouter API error: {response.status_code} - {response.text}")
                return self._estimate_with_fallback(defect_type, area_sqm)
            
            response_json = response.json()
            response_text = response_json['choices'][0]['message']['content']
            
            # Try to extract JSON
            try:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
                estimate = json.loads(json_str)
                estimate['method'] = 'llm_based'
                estimate['success'] = True
                estimate['defect_type'] = defect_type
                estimate['area_sqm'] = area_sqm
                return estimate
            except Exception as je:
                # If JSON parsing fails, use fallback
                print(f"Could not parse LLM response: {je}")
                return self._estimate_with_fallback(defect_type, area_sqm)
        
        except Exception as e:
            print(f"LLM error: {e}. Falling back to rule-based estimation.")
            return self._estimate_with_fallback(defect_type, area_sqm)


def main():
    """Main execution."""
    print("\n" + "="*70)
    print("ROADVISION PHASE 2: COST ESTIMATION")
    print("="*70)
    
    # Load detections with metrics
    detections_path = Path(__file__).parent / "detections_with_metrics.json"
    
    if not detections_path.exists():
        print(f"\n❌ Error: {detections_path} not found")
        print("Please run phase1_metric_conversion.py first")
        return
    
    with open(detections_path, 'r') as f:
        detections = json.load(f)
    
    print(f"\n[1/3] Loading detections with metrics...")
    valid_detections = [d for d in detections if d.get('valid', False)]
    print(f"✅ Found {len(valid_detections)} valid detections")
    
    # Initialize cost estimator - use LLM if API key available
    api_key = os.environ.get('OPENROUTER_API_KEY')
    use_llm = api_key is not None
    
    print(f"\n[2/3] Initializing cost estimator...")
    estimator = CostEstimator(use_llm=use_llm, api_key=api_key)
    
    if use_llm:
        print(f"✅ Cost estimator ready (LLM mode: OpenRouter API)")
    else:
        print(f"✅ Cost estimator ready (Fallback mode: rule-based)")
    
    # Estimate costs
    print(f"\n[3/3] Estimating repair costs...\n")
    
    results = []
    cost_by_type = {}
    
    print(f"{'Defect':<20} {'Area (m²)':<12} {'Severity':<10} {'Cost (₹)':<12} {'Method':<10}")
    print("-" * 65)
    
    for detection in valid_detections:
        estimate = estimator.estimate_repair_cost(detection)
        
        result = {
            'defect': detection,
            'cost_estimate': estimate,
            'success': estimate.get('success', False)
        }
        results.append(result)
        
        # Track by type
        defect_type = detection['class']
        if defect_type not in cost_by_type:
            cost_by_type[defect_type] = {
                'count': 0,
                'total_area': 0,
                'total_cost': 0,
                'costs': [],
                'methods': []
            }
        
        cost_by_type[defect_type]['count'] += 1
        cost_by_type[defect_type]['total_area'] += detection['area_sqm']
        cost_by_type[defect_type]['total_cost'] += estimate.get('total_cost', 0)
        cost_by_type[defect_type]['costs'].append(estimate.get('total_cost', 0))
        cost_by_type[defect_type]['methods'].append(estimate.get('method', 'unknown'))
        
        # Print row
        method = estimate.get('method', 'unknown')[:6]
        severity = estimate.get('severity', 'N/A')
        cost = estimate.get('total_cost', 0)
        print(f"{defect_type:<20} {detection['area_sqm']:<12.3f} {severity:<10} {cost:<12,.0f} {method:<10}")
    
    # Save results
    output_path = Path(__file__).parent / "detections_with_costs.json"
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("COST SUMMARY")
    print("="*70)
    
    total_cost = 0
    for defect_type in sorted(cost_by_type.keys()):
        stats = cost_by_type[defect_type]
        avg_cost = stats['total_cost'] / stats['count'] if stats['count'] > 0 else 0
        total_cost += stats['total_cost']
        
        print(f"\n{defect_type.upper().replace('_', ' ')}:")
        print(f"  Count: {stats['count']}")
        print(f"  Total Area: {stats['total_area']:.2f} m²")
        print(f"  Average Cost: ₹{avg_cost:,.0f}")
        print(f"  Total Cost: ₹{stats['total_cost']:,.0f}")
        print(f"  Methods Used: {', '.join(set(stats['methods']))}")
    
    print("\n" + "="*70)
    print(f"TOTAL REPAIR COST: ₹{total_cost:,.0f}")
    print("="*70)
    
    print(f"\n✅ Results saved to: detections_with_costs.json")
    print(f"   Total detections: {len(results)}")
    print(f"   Cost estimation method: {'LLM (OpenRouter)' if use_llm else 'Fallback (Rule-based)'}")
    print(f"\n✓ Ready for Phase 3: RQI Calculation")


if __name__ == "__main__":
    main()
