# Exploiting Fee Differences: Triple-Difference Strategy

## Key Insight: Treatment Intensity Variation

NYC congestion pricing applies to all TLC-regulated vehicles entering the CPZ, but the **fee structure and how fees are passed to consumers** may differ by vehicle type:

- **Yellow Cabs**: Traditional taxis, fees typically added to meter fare
- **Green Cabs**: Boro taxis, similar to yellow but limited geographic scope
- **FHV/FHVHV**: App-based ride-sharing (Uber, Lyft), fees typically shown as separate line item

If fees differ by vehicle type OR if the way fees are passed to consumers differs, this creates valuable identifying variation beyond just "treated vs control."

## Available Data: Fee Columns

From schema inspection:
- **Yellow/Green**: `cbd_congestion_fee` column (added in 2025)
- **FHVHV**: `cbd_congestion_fee` column (added in 2025)
- **FHV**: May not have fee column (simpler structure)

**Key Question**: Do the actual fee amounts differ, or just how they're collected?

## Strategies to Exploit Fee Differences

### Strategy 1: Triple-Difference (DDD) Design ⭐ RECOMMENDED

Compare: **(Yellow vs Other TLC) × (CPZ vs Non-CPZ) × (Pre vs Post)**

**Specification**:
```
Y_ijt = α_i + γ_j + λ_t 
      + β₁(Yellow_i × CPZ_j) 
      + β₂(Yellow_i × Post_t) 
      + β₃(CPZ_j × Post_t)
      + β₄(Yellow_i × CPZ_j × Post_t) + ε_ijt
```

Where:
- i = vehicle type (Yellow, Green, FHV, FHVHV)
- j = CPZ category (Internal, Inbound, Outbound, External)
- t = time (month)
- Y_ijt = market share or trip count

**Interpretation**: 
β₄ captures the differential impact on yellow cabs in CPZ areas after treatment, relative to other TLC vehicles in CPZ areas, controlling for:
- Yellow cab-specific time trends
- CPZ-specific time trends
- Overall post-period changes

**Advantages**:
- Triple-difference is more robust to confounding than DiD
- Controls for yellow cab-specific trends (e.g., general industry decline)
- Controls for CPZ-specific trends (e.g., general changes in CPZ traffic)
- Identifies effect specific to yellow cabs in CPZ

### Strategy 2: Fee Amount Analysis (If Fees Differ)

If we can extract or compute actual fee amounts by vehicle type:

**Treatment Intensity Approach**:
```
Y_ijt = α_i + γ_t + β(Fee_Amount_ijt × Post_t) + X'δ + ε_ijt
```

**Data needed**:
- Actual fee amounts by vehicle type from the `cbd_congestion_fee` column
- Compare average fees: Yellow vs Green vs FHVHV
- Test if fee differences explain market share changes

### Strategy 3: Yellow vs Green Cab Comparison

Since both are taxis but may have different fee structures or business models:

**Within-Taxi Industry Analysis**:
```
Y_ijt = α_i + γ_t + β(Yellow_i × CPZ_j × Post_t) + ε_ijt
```

Uses green cabs as control for yellow cabs, controlling for general taxi industry trends.

### Strategy 4: Relative Market Share Analysis

Instead of absolute market share, analyze yellow cab share relative to specific competitors:

**Outcomes**:
- Yellow share of (Yellow + Green) - taxi industry competition
- Yellow share of (Yellow + FHV) - traditional vs app-based
- Yellow share of (Yellow + FHVHV) - high-volume comparison

**Advantage**: Controls for aggregate market shifts, focuses on substitution between vehicle types.

## Implementation Plan

### Step 1: Extract Fee Data
```python
# Read fee columns from 2025 data (post-treatment)
# Compute average fees by:
#   - Vehicle type (yellow, green, fhvhv)
#   - CPZ category (internal, inbound, outbound)
#   - Time period

# Test hypothesis: Do fees differ by vehicle type?
# If yes → use fee differences as treatment intensity
# If no → use vehicle type differences (different fee structures)
```

### Step 2: Implement Triple-Difference

**Specification**:
```python
# Reshape data to long format: vehicle_type × category × month
# Create triple interaction: yellow × cpz_category × post
# Estimate with fixed effects for vehicle_type, category, month
# Cluster standard errors appropriately
```

**Key coefficient**: β(Yellow × CPZ × Post)

**Interpretation**: Additional effect on yellow cabs in CPZ areas beyond:
- General yellow cab trends
- General CPZ trends  
- General post-period changes

### Step 3: Compare to Current DiD Results

- DDD should be more robust
- Can compare β₄ (DDD) to current DiD estimates
- Should find similar magnitudes if identification is valid

## Research Questions to Answer

1. **Do yellow cabs have different congestion pricing fees than FHV/FHVHV?**
   - Check `cbd_congestion_fee` column means by vehicle type

2. **Are fees passed to consumers differently?**
   - Yellow cabs: added to meter (less transparent?)
   - FHV/FHVHV: separate line item (more transparent?)
   - This could affect demand differently

3. **Does this create substitution effects we can identify?**
   - Consumers switch from FHV to yellow if yellow fees are lower/less visible?
   - Or switch from yellow to FHV if FHV handles fees better?

4. **Can we use fee differences as an instrument?**
   - If fees are exogenous policy variation
   - Could instrument vehicle type choice with fee differences

## Expected Results

If fee structures differ:
- **Yellow cabs benefit more**: If yellow cab fees are lower or less visible
- **Yellow cabs benefit less**: If yellow cab fees are higher or more visible
- **No differential**: If fees are identical and passed through identically

The DDD estimator will capture this differential effect cleanly.

## Advantages Over Current DiD

1. **More robust identification**: Triple-difference controls for more confounders
2. **Exploits policy variation**: Uses variation in how treatment (congestion pricing) applies
3. **Cleaner interpretation**: Effect specific to yellow cabs in CPZ
4. **Addresses concerns**: Controls for yellow cab-specific trends that might confound DiD

## Next Steps

1. Extract and analyze fee data from parquet files
2. Implement triple-difference regression
3. Compare DDD results to current DiD results
4. Test if fee amounts explain differential effects
5. Report both DiD and DDD for robustness

