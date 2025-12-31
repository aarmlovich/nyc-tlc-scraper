"""Causal inference analysis for congestion pricing impact on Yellow Cab market share."""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from scipy import stats
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)

# Congestion pricing launch date
CONGESTION_PRICING_START = pd.Timestamp('2025-01-05')


def load_market_share_data(results_file: Path) -> pd.DataFrame:
    """Load market share results data.
    
    Args:
        results_file: Path to market_share_results.csv
        
    Returns:
        DataFrame with market share data
    """
    df = pd.read_csv(results_file)
    df['date'] = pd.to_datetime(df['date'])
    return df


def prepare_did_data(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare data for difference-in-differences analysis.
    
    Args:
        df: Market share DataFrame
        
    Returns:
        DataFrame prepared for DiD analysis
    """
    df = df.copy()
    
    # Create treatment indicator (1 if after congestion pricing start)
    df['post_treatment'] = (df['date'] >= CONGESTION_PRICING_START).astype(int)
    
    # Create treatment group indicator
    # Treated: Internal, Inbound, Outbound (trips involving CPZ)
    # Control: External (trips completely outside CPZ)
    df['treated'] = df['category'].isin(['Internal', 'Inbound', 'Outbound']).astype(int)
    
    # Create interaction term (treatment * post)
    df['treatment_effect'] = df['treated'] * df['post_treatment']
    
    # Create time variable (days since treatment)
    df['days_since_treatment'] = (df['date'] - CONGESTION_PRICING_START).dt.days
    
    # Create month-year identifier
    df['month_year'] = df['date'].dt.to_period('M')
    
    return df


def difference_in_differences_analysis(df: pd.DataFrame) -> dict:
    """Perform difference-in-differences estimation.
    
    Args:
        df: Prepared DiD DataFrame
        
    Returns:
        Dictionary with DiD results
    """
    # Split data into pre and post periods
    pre_period = df[df['post_treatment'] == 0]
    post_period = df[df['post_treatment'] == 1]
    
    # Calculate means for each group and period
    pre_treated = pre_period[pre_period['treated'] == 1]['yellow_share'].mean()
    pre_control = pre_period[pre_period['treated'] == 0]['yellow_share'].mean()
    post_treated = post_period[post_period['treated'] == 1]['yellow_share'].mean()
    post_control = post_period[post_period['treated'] == 0]['yellow_share'].mean()
    
    # DiD estimator
    did_estimate = (post_treated - pre_treated) - (post_control - pre_control)
    
    # Calculate standard errors using regression approach
    # Y = β0 + β1*treated + β2*post + β3*(treated*post) + ε
    # β3 is the DiD estimator
    
    # Prepare regression data
    X = df[['treated', 'post_treatment', 'treatment_effect']].values
    y = df['yellow_share'].values
    
    # Fit regression
    model = LinearRegression()
    model.fit(X, y)
    
    # Get coefficients
    beta_0 = model.intercept_
    beta_1, beta_2, beta_3 = model.coef_
    
    # Calculate residuals for standard error
    y_pred = model.predict(X)
    residuals = y - y_pred
    mse = np.mean(residuals**2)
    
    # Standard errors (simplified - in practice would use robust SE)
    n = len(df)
    X_with_intercept = np.column_stack([np.ones(n), X])
    se_beta_3 = np.sqrt(mse * np.linalg.inv(X_with_intercept.T @ X_with_intercept)[3, 3])
    
    # T-statistic and p-value
    t_stat = beta_3 / se_beta_3
    p_value = 2 * (1 - stats.t.cdf(abs(t_stat), df=n-4))
    
    results = {
        'did_estimate': did_estimate,
        'beta_3': beta_3,
        'se_beta_3': se_beta_3,
        't_stat': t_stat,
        'p_value': p_value,
        'pre_treated': pre_treated,
        'pre_control': pre_control,
        'post_treated': post_treated,
        'post_control': post_control,
        'pre_diff': pre_treated - pre_control,
        'post_diff': post_treated - post_control,
    }
    
    return results


def category_specific_did(df: pd.DataFrame) -> pd.DataFrame:
    """Perform DiD analysis for each category separately (using External as control).
    
    Args:
        df: Market share DataFrame
        
    Returns:
        DataFrame with DiD results for each category
    """
    control_category = 'External'
    control_data = df[df['category'] == control_category].copy()
    
    results = []
    
    for category in ['Internal', 'Inbound', 'Outbound']:
        treated_data = df[df['category'] == category].copy()
        
        # Merge with control to align dates
        merged = treated_data.merge(
            control_data[['date', 'yellow_share']],
            on='date',
            suffixes=('_treated', '_control')
        )
        
        merged['post_treatment'] = (merged['date'] >= CONGESTION_PRICING_START).astype(int)
        
        # Calculate means
        pre_treated = merged[merged['post_treatment'] == 0]['yellow_share_treated'].mean()
        pre_control = merged[merged['post_treatment'] == 0]['yellow_share_control'].mean()
        post_treated = merged[merged['post_treatment'] == 1]['yellow_share_treated'].mean()
        post_control = merged[merged['post_treatment'] == 1]['yellow_share_control'].mean()
        
        did = (post_treated - pre_treated) - (post_control - pre_control)
        
        # Simple standard error calculation
        pre_diff = merged[merged['post_treatment'] == 0]['yellow_share_treated'] - merged[merged['post_treatment'] == 0]['yellow_share_control']
        post_diff = merged[merged['post_treatment'] == 1]['yellow_share_treated'] - merged[merged['post_treatment'] == 1]['yellow_share_control']
        
        se = np.sqrt(pre_diff.var() / len(pre_diff) + post_diff.var() / len(post_diff))
        t_stat = did / se if se > 0 else 0
        p_value = 2 * (1 - stats.t.cdf(abs(t_stat), df=len(merged)-4)) if se > 0 else 1
        
        results.append({
            'category': category,
            'did_estimate': did,
            'se': se,
            't_stat': t_stat,
            'p_value': p_value,
            'pre_treated': pre_treated,
            'post_treated': post_treated,
            'pre_control': pre_control,
            'post_control': post_control,
        })
    
    return pd.DataFrame(results)


def plot_event_study(df: pd.DataFrame, output_file: Path):
    """Create event study plot showing market share before and after treatment.
    
    Args:
        df: Market share DataFrame
        output_file: Path to save plot
    """
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    axes = axes.flatten()
    
    categories = ['Internal', 'Inbound', 'Outbound', 'External']
    colors = {'Internal': '#1f77b4', 'Inbound': '#ff7f0e', 'Outbound': '#2ca02c', 'External': '#d62728'}
    
    for idx, category in enumerate(categories):
        ax = axes[idx]
        cat_data = df[df['category'] == category].copy().sort_values('date')
        
        # Plot line
        ax.plot(cat_data['date'], cat_data['yellow_share'], 
                marker='o', linewidth=2, markersize=6, 
                color=colors[category], label=category)
        
        # Add vertical line for treatment start
        ax.axvline(CONGESTION_PRICING_START, color='red', linestyle='--', 
                   linewidth=2, alpha=0.7, label='Congestion Pricing Start')
        
        # Add shaded region for pre/post
        ax.axvspan(cat_data['date'].min(), CONGESTION_PRICING_START, 
                   alpha=0.1, color='gray', label='Pre-treatment')
        
        ax.set_title(f'{category} - Yellow Cab Market Share', fontsize=12, fontweight='bold')
        ax.set_xlabel('Date', fontsize=10)
        ax.set_ylabel('Market Share (%)', fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best', fontsize=9)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    plt.suptitle('Event Study: Yellow Cab Market Share Before and After Congestion Pricing Launch\n(January 5, 2025)', 
                 fontsize=14, fontweight='bold', y=0.995)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Saved event study plot to {output_file}")
    plt.close()


def plot_did_comparison(df: pd.DataFrame, output_file: Path):
    """Create DiD comparison plot showing treated vs control groups.
    
    Args:
        df: Market share DataFrame
        output_file: Path to save plot
    """
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Aggregate treated categories
    treated_cats = df[df['category'].isin(['Internal', 'Inbound', 'Outbound'])].copy()
    treated_agg = treated_cats.groupby('date')['yellow_share'].mean().reset_index()
    treated_agg['group'] = 'Treated (Internal + Inbound + Outbound)'
    
    control_data = df[df['category'] == 'External'].copy()
    control_data['group'] = 'Control (External)'
    
    # Plot
    ax.plot(treated_agg['date'], treated_agg['yellow_share'], 
            marker='o', linewidth=3, markersize=8, 
            color='#1f77b4', label='Treated (CPZ-related trips)')
    ax.plot(control_data['date'], control_data['yellow_share'], 
            marker='s', linewidth=3, markersize=8, 
            color='#d62728', label='Control (External trips)')
    
    # Add vertical line for treatment
    ax.axvline(CONGESTION_PRICING_START, color='red', linestyle='--', 
               linewidth=2, alpha=0.7, label='Congestion Pricing Start (Jan 5, 2025)')
    
    # Add shaded regions
    ax.axvspan(df['date'].min(), CONGESTION_PRICING_START, 
               alpha=0.1, color='gray', label='Pre-treatment period')
    
    ax.set_title('Difference-in-Differences: Treated vs Control Groups', 
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Date', fontsize=12, fontweight='bold')
    ax.set_ylabel('Yellow Cab Market Share (%)', fontsize=12, fontweight='bold')
    ax.legend(loc='best', fontsize=11)
    ax.grid(True, alpha=0.3)
    
    # Format x-axis
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    logger.info(f"Saved DiD comparison plot to {output_file}")
    plt.close()


def main():
    """Main causal inference analysis function."""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Setup paths
    project_root = Path(__file__).parent.parent
    input_file = project_root / 'output' / 'market_share_results.csv'
    output_dir = project_root / 'output'
    output_dir.mkdir(exist_ok=True)
    
    # Load data
    logger.info("Loading market share data...")
    df = load_market_share_data(input_file)
    logger.info(f"Loaded {len(df)} observations")
    
    # Prepare DiD data
    logger.info("Preparing DiD data...")
    did_df = prepare_did_data(df)
    
    # Overall DiD analysis
    logger.info("Performing difference-in-differences analysis...")
    did_results = difference_in_differences_analysis(did_df)
    
    # Category-specific DiD
    logger.info("Performing category-specific DiD analysis...")
    category_did = category_specific_did(df)
    
    # Print results
    print("\n" + "="*80)
    print("DIFFERENCE-IN-DIFFERENCES ANALYSIS RESULTS")
    print("="*80)
    print(f"\nTreatment Date: {CONGESTION_PRICING_START.date()}")
    print(f"\nOverall DiD Results:")
    print(f"  DiD Estimate: {did_results['did_estimate']:.2f} percentage points")
    print(f"  Standard Error: {did_results['se_beta_3']:.2f}")
    print(f"  T-statistic: {did_results['t_stat']:.2f}")
    print(f"  P-value: {did_results['p_value']:.4f}")
    print(f"\n  Pre-treatment means:")
    print(f"    Treated groups: {did_results['pre_treated']:.2f}%")
    print(f"    Control (External): {did_results['pre_control']:.2f}%")
    print(f"    Difference: {did_results['pre_diff']:.2f} percentage points")
    print(f"  Post-treatment means:")
    print(f"    Treated groups: {did_results['post_treated']:.2f}%")
    print(f"    Control (External): {did_results['post_control']:.2f}%")
    print(f"    Difference: {did_results['post_diff']:.2f} percentage points")
    
    print(f"\nCategory-Specific DiD Results:")
    print(category_did.to_string(index=False))
    
    # Save results
    results_file = output_dir / 'did_results.csv'
    category_did.to_csv(results_file, index=False)
    logger.info(f"Saved DiD results to {results_file}")
    
    # Create visualizations
    logger.info("Creating visualizations...")
    event_study_file = output_dir / 'event_study.png'
    plot_event_study(df, event_study_file)
    
    did_plot_file = output_dir / 'did_comparison.png'
    plot_did_comparison(df, did_plot_file)
    
    print("\n" + "="*80)
    print("Analysis complete!")
    print(f"Results saved to: {results_file}")
    print(f"Event study plot: {event_study_file}")
    print(f"DiD comparison plot: {did_plot_file}")
    print("="*80)
    
    return did_results, category_did


if __name__ == '__main__':
    main()

