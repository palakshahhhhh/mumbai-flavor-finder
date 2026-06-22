from flask import Flask, render_template, request, redirect, url_for
import pandas as pd
import random

app = Flask(__name__)

# Load the cleaned dataset once when the server starts
try:
    df = pd.read_csv('Zomato_Mumbai_Cleaned.csv')
except Exception as e:
    print(f"Error loading CSV file: {e}")
    df = pd.DataFrame()

@app.route('/', methods=['GET', 'POST'])
def index():
    if df.empty:
        return "Error: Cleaned dataset not found. Please ensure Zomato_Mumbai_Cleaned.csv is in your project directory."

    # 1. Base lists for dropdown filters
    regions = sorted(df['REGION'].dropna().unique())
    all_cuisines = set()
    for x in df['CUSINE_CATEGORY'].dropna().unique():
        for cuisine in x.split(','):
            all_cuisines.add(cuisine.strip())
    cuisines = sorted(list(all_cuisines))

    # 2. Track form parameters
    selected_region = ""
    selected_cuisine = ""
    max_price = ""
    search_name = ""
    sort_by = "rating" 

    if request.method == 'POST':
        selected_region = request.form.get('region', '')
        selected_cuisine = request.form.get('cuisine', '')
        max_price = request.form.get('max_price', '')
        search_name = request.form.get('search_name', '')
        sort_by = request.form.get('sort_by', 'rating')

        # Filter workflow
        filtered_df = df.copy()

        if search_name:
            filtered_df = filtered_df[filtered_df['NAME'].str.contains(search_name, case=False, na=False)]
        if selected_region:
            filtered_df = filtered_df[filtered_df['REGION'] == selected_region]
        if selected_cuisine:
            filtered_df = filtered_df[filtered_df['CUSINE_CATEGORY'].str.contains(selected_cuisine, case=False, na=False)]
        if max_price:
            try:
                filtered_df = filtered_df[filtered_df['PRICE'] <= int(max_price)]
            except ValueError:
                pass

        # Dynamic Sorting Execution
        if sort_by == 'votes':
            filtered_df = filtered_df.sort_values(by='VOTES', ascending=False)
        elif sort_by == 'price_low':
            filtered_df = filtered_df.sort_values(by='PRICE', ascending=True)
        elif sort_by == 'price_high':
            filtered_df = filtered_df.sort_values(by='PRICE', ascending=False)
        else: # Default: 'rating'
            filtered_df = filtered_df.sort_values(by='RATING', ascending=False)

        results = filtered_df.head(20).to_dict(orient='records')
        is_initial_load = False
    else:
        # INITIAL LOAD: Automatically pull the top 9 highest-rated spots with high engagement
        trending_df = df[df['RATING'] >= 4.2].sort_values(by='VOTES', ascending=False)
        results = trending_df.head(9).to_dict(orient='records')
        is_initial_load = True

    return render_template(
        'index.html', 
        regions=regions, 
        cuisines=cuisines, 
        results=results,
        selected_region=selected_region,
        selected_cuisine=selected_cuisine,
        max_price=max_price,
        search_name=search_name,
        sort_by=sort_by,
        surprise_restaurant=None,
        is_initial_load=is_initial_load
    )

@app.route('/surprise')
def surprise():
    if df.empty:
        return "Error: Cleaned dataset not found."

    # 1. Filter for premium spots for the randomizer engine
    gems_df = df[df['RATING'] >= 4.0]
    if gems_df.empty:
        gems_df = df

    random_row = gems_df.sample(n=1).to_dict(orient='records')[0]

    # 2. Re-fetch base structural dropdown lists
    regions = sorted(df['REGION'].dropna().unique())
    all_cuisines = set()
    for x in df['CUSINE_CATEGORY'].dropna().unique():
        for cuisine in x.split(','):
            all_cuisines.add(cuisine.strip())
    cuisines = sorted(list(all_cuisines))

    # 3. BACKGROUND FIX: Pull trending rows to display behind the popup window
    trending_df = df[df['RATING'] >= 4.2].sort_values(by='VOTES', ascending=False)
    background_results = trending_df.head(9).to_dict(orient='records')

    return render_template(
        'index.html', 
        regions=regions, 
        cuisines=cuisines, 
        results=background_results,  # Beautiful trending rows in the background!
        selected_region="",
        selected_cuisine="",
        max_price="",
        search_name="",
        sort_by="rating",
        surprise_restaurant=random_row,
        is_initial_load=True          # Keeps the header matching the background rows
    )

if __name__ == '__main__':
    app.run(debug=True)