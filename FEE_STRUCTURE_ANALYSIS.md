# Congestion Pricing Fee Structure Analysis

## Actual Fee Structure (2025)

### New 2025 Congestion Pricing Fees (CBD Toll)
- **High-Volume For-Hire Vehicles (FHVHV - Uber/Lyft)**: **$1.50 per trip**
- **Yellow Taxis, Green Cabs, Black Cars**: **$0.75 per trip**
- **Commuter Vans**: Exempt

### Existing 2019 State Surcharges (Still in Effect)
- **Yellow Taxis**: $2.50 per trip
- **For-Hire Vehicles (FHV/FHVHV - Uber/Lyft)**: $2.75 per trip
- **Shared/Pool Trips**: $0.75 per trip

## Total Fees Per CPZ Trip (2025)

**Yellow/Green Cabs**: 
- New fee: $0.75
- Existing surcharge: $2.50
- **TOTAL: $3.25 per trip**

**FHVHV (Uber/Lyft)**:
- New fee: $1.50
- Existing surcharge: $2.75
- **TOTAL: $4.25 per trip**

**Difference**: **$1.00 advantage for yellow cabs**

**Shared/Pool Trips**:
- New fee: $0.75
- Existing surcharge: $0.75
- **TOTAL: $1.50 per trip**

## Key Insights for Causal Inference

### 1. Treatment Intensity Variation

The **$1.00 fee difference** creates natural treatment intensity variation:
- Yellow cabs: Lower total fees ($3.25)
- FHVHV: Higher total fees ($4.25)
- This explains why yellow cab market share increased!

### 2. Triple-Difference Identification Strategy

Compare: **(Yellow vs FHVHV) × (CPZ vs Non-CPZ) × (Pre vs Post)**

**Mechanism**: 
- Pre-2025: Both yellow and FHVHV had similar surcharges ($2.50 vs $2.75)
- Post-2025: Yellow gets $1.00 fee advantage ($3.25 vs $4.25)
- This $1.00 difference should drive substitution from FHVHV to yellow cabs

### 3. Fee Structure Explains Results

Our DiD results showed:
- Internal trips: +3.63 pp (largest effect)
- Inbound trips: +2.25 pp
- Outbound trips: +1.18 pp

**Hypothesis**: The $1.00 fee advantage drives these gains, especially for Internal trips (most CPZ exposure).

## Enhanced Analysis Strategy

### Strategy 1: Fee Difference as Treatment Intensity

**Specification**:
```
Y_ijt = α_i + γ_j + λ_t 
      + β₁(Yellow_i × CPZ_j) 
      + β₂(Yellow_i × Post_t) 
      + β₃(CPZ_j × Post_t)
      + β₄(Yellow_i × CPZ_j × Post_t) + ε_ijt
```

**Interpretation**: 
- β₄ captures effect of $1.00 fee advantage on yellow cab market share
- Should be positive (yellow gains from lower fees)
- Magnitude should reflect price sensitivity of consumers

### Strategy 2: Fee Elasticity Estimation

**Specification**:
```
ΔMarketShare = β × ΔFeeDifference + controls
```

Where:
- ΔFeeDifference = $1.00 (yellow advantage post-2025)
- β = fee elasticity of market share

**Expected**: β < 0 (higher fees → lower market share for that vehicle type)

### Strategy 3: Compare Yellow vs Green (Same Fee Structure)

Yellow and Green cabs have **identical fee structure** ($3.25 total):
- New fee: $0.75
- Existing surcharge: $2.50 (yellow) / similar (green)

**Use Green as Control for Yellow**:
- Tests if effects are specific to yellow cabs
- Controls for general taxi industry trends
- If effects differ: suggests factors beyond fees (brand, convenience, etc.)

### Strategy 4: Fee Pass-Through Analysis

**Key Question**: How are fees passed to consumers?

- **Yellow Cabs**: Fees likely added to meter (may be less visible/transparent)
- **FHVHV**: Fees shown as separate line item in app (more visible/transparent)

**Hypothesis**: 
- More visible fees → stronger demand response
- If true, FHVHV should lose MORE market share than fee difference suggests
- This could explain why yellow gains exceed what $1.00 difference would predict

## Research Questions

1. **Does the $1.00 fee difference fully explain market share changes?**
   - Compare actual effects to predicted effects from fee elasticity
   - Test if magnitude matches fee difference

2. **Do Yellow and Green cabs respond similarly?** (Same fee structure)
   - If different: suggests non-fee factors matter
   - If similar: confirms fee structure drives effects

3. **How does fee visibility affect demand?**
   - Yellow: fees in meter (less visible?)
   - FHVHV: fees as line item (more visible?)
   - Test if visibility amplifies fee effects

4. **Is there heterogeneity by trip category?**
   - Internal trips: Most fee exposure → largest effect (confirmed: +3.63 pp)
   - Inbound/Outbound: Partial exposure → moderate effects (confirmed)
   - External: No fees → no effect (confirmed: minimal change)

## Expected Results

Given the $1.00 fee advantage for yellow cabs:

1. **Yellow cab market share should increase** in CPZ-related trips ✅ (confirmed)
2. **Effect should be largest for Internal trips** ✅ (confirmed: +3.63 pp)
3. **Effect should be proportional to fee difference** - needs testing
4. **Yellow vs Green should show similar effects** (same fee structure) - needs testing

## Implementation Plan

### Step 1: Verify Fee Structure in Data
- Extract `cbd_congestion_fee` from 2025 data
- Compute average fees by vehicle type
- Verify: Yellow/Green ≈ $0.75, FHVHV ≈ $1.50

### Step 2: Triple-Difference Regression
- Estimate β₄ (Yellow × CPZ × Post)
- This captures $1.00 fee advantage effect
- Compare to DiD estimates (should align)

### Step 3: Fee Elasticity Calculation
- Estimate: ΔMarketShare / ΔFeeDifference
- Compare to literature on transportation fee elasticities
- Test if magnitude is reasonable

### Step 4: Yellow vs Green Comparison
- Since they have same fee structure, should show similar effects
- If different: investigate why (geography? demand? other factors?)

### Step 5: Mechanism Testing
- Test if fee visibility explains additional variation
- Test if effects are proportional to fee exposure (Internal > Inbound/Outbound > External)

## Advantages of This Approach

1. **Clear mechanism**: Fee difference explains effects
2. **Policy-relevant**: Directly tests impact of fee structure
3. **Robust identification**: Triple-difference is more credible than DiD
4. **Quantifiable**: Can estimate fee elasticity
5. **Testable predictions**: Multiple testable implications

## Key Takeaway

The **$1.00 fee advantage for yellow cabs** provides clean identifying variation for:
- Triple-difference analysis
- Fee elasticity estimation  
- Mechanism testing
- Policy evaluation

This transforms the analysis from "congestion pricing affects market share" to "a $1.00 fee difference causes X percentage point change in market share" - a much stronger causal claim.

