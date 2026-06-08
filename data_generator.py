import os
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

def generate_data():
    np.random.seed(42)
    random.seed(42)

    print("Generating synthetic retail dataset...")

    # Parameters
    num_customers = 1500
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2025, 12, 31)
    total_days = (end_date - start_date).days

    # Customer profiles
    customer_ids = [f"CUST{i:04d}" for i in range(1, num_customers + 1)]
    regions = ["Baku", "Ganja", "Sumqayit", "Lankaran"]
    channels = ["Online", "In-Store"]
    categories = ["Electronics", "Clothing", "Home & Kitchen", "Books"]
    
    # Assign each customer a region and a profile
    customer_profiles = {}
    for cust in customer_ids:
        # Assign region with Baku having highest weight
        region = random.choices(regions, weights=[0.60, 0.18, 0.15, 0.07], k=1)[0]
        # Assign favorite category
        fav_category = random.choice(categories)
        # Assign customer loyalty type: 'Loyal', 'Regular', 'One-time', 'Churned'
        loyalty_type = random.choices(
            ['Loyal', 'Regular', 'One-time', 'Sleeper'], 
            weights=[0.15, 0.35, 0.30, 0.20], 
            k=1
        )[0]
        
        # Determine when they first bought (their cohort entry)
        # Some enter early, some later
        first_purchase_day = random.randint(0, int(total_days * 0.85))
        cohort_date = start_date + timedelta(days=first_purchase_day)
        
        customer_profiles[cust] = {
            'region': region,
            'fav_category': fav_category,
            'loyalty_type': loyalty_type,
            'cohort_date': cohort_date
        }

    transactions = []
    order_id_counter = 100001

    for cust, profile in customer_profiles.items():
        cohort_date = profile['cohort_date']
        loyalty = profile['loyalty_type']
        
        # Determine number of transactions based on loyalty type
        if loyalty == 'Loyal':
            num_tx = random.randint(6, 18)
            avg_gap = random.randint(20, 60)
        elif loyalty == 'Regular':
            num_tx = random.randint(3, 8)
            avg_gap = random.randint(45, 120)
        elif loyalty == 'Sleeper':
            num_tx = random.randint(2, 4)
            avg_gap = random.randint(180, 300)
        else: # One-time
            num_tx = 1
            avg_gap = 0
            
        current_date = cohort_date
        
        for i in range(num_tx):
            if current_date > end_date:
                break
                
            # Determine order amount
            if profile['fav_category'] == 'Electronics':
                amount = round(random.uniform(150.0, 1200.0), 2)
            elif profile['fav_category'] == 'Home & Kitchen':
                amount = round(random.uniform(40.0, 350.0), 2)
            elif profile['fav_category'] == 'Clothing':
                amount = round(random.uniform(20.0, 180.0), 2)
            else: # Books
                amount = round(random.uniform(10.0, 75.0), 2)
                
            # Randomize category slightly to simulate variety
            category = random.choices(
                [profile['fav_category'], random.choice(categories)],
                weights=[0.75, 0.25],
                k=1
            )[0]
            
            channel = random.choices(channels, weights=[0.55, 0.45], k=1)[0]
            
            transactions.append({
                'order_id': f"ORD{order_id_counter}",
                'customer_id': cust,
                'order_date': current_date.strftime('%Y-%m-%d'),
                'amount': amount,
                'category': category,
                'region': profile['region'],
                'sales_channel': channel
            })
            
            order_id_counter += 1
            
            # Add time gap for the next order
            if avg_gap > 0:
                current_date += timedelta(days=int(random.gauss(avg_gap, avg_gap * 0.2)))
                # Add a bit of noise to avoid exact dates
                current_date += timedelta(days=random.randint(-3, 3))

    df = pd.DataFrame(transactions)
    df = df.sort_values(by='order_date').reset_index(drop=True)
    
    # Ensure directories exist
    os.makedirs('data', exist_ok=True)
    df.to_csv('data/transactions.csv', index=False)
    
    print(f"Generated {len(df)} transactions for {num_customers} customers.")
    print("Dataset saved to data/transactions.csv")

if __name__ == '__main__':
    generate_data()
