from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time

def setup_driver():
    """Setup Chrome driver with options"""
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), 
        options=chrome_options
    )
    return driver

def scroll_to_load_all_categories(driver, max_scrolls=80):
    """Scroll down slowly to load ALL 64 category sections"""
    print("\n🔄 Scrolling to load all 64 categories...")
    last_height = driver.execute_script("return document.body.scrollHeight")
    scroll_pause = 5  # Increased pause time
    no_change_count = 0
    
    for i in range(max_scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause)
        
        new_height = driver.execute_script("return document.body.scrollHeight")
        print(f"   Scroll {i+1}/{max_scrolls} - Height: {new_height}px")
        
        if new_height == last_height:
            no_change_count += 1
            if no_change_count >= 5:  # Wait longer before stopping
                print("✅ Reached bottom of page!")
                break
        else:
            no_change_count = 0
            
        last_height = new_height
    
    # Scroll back to top very slowly to ensure everything loads
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(5)  # Longer wait at top

def find_all_categories(driver):
    """Find all category sections"""
    print("\n🔍 Finding all categories...")
    categories = []
    see_all_links = driver.find_elements(By.XPATH, "//a[contains(text(), 'See all')]")
    print(f"   Found {len(see_all_links)} 'See all' links")
    
    for link in see_all_links:
        try:
            parent_section = link.find_element(By.XPATH, "./ancestor::div[contains(@data-testid, 'store-desktop-catalog-section')]")
            category_name_element = parent_section.find_element(By.XPATH, ".//div[@data-testid='catalog-section-title']//span[@data-testid='rich-text']")
            category_name = category_name_element.text.strip()
            
            if category_name:
                categories.append({'name': category_name, 'link': link})
                print(f"   ✓ Found: {category_name}")
        except:
            continue
    
    print(f"\n✅ Total categories found: {len(categories)}")
    return categories

def scrape_products_from_category(driver, category_name, max_price=1.50):
    """Scrape products from current category page"""
    print(f"\n📦 Scraping '{category_name}' category...")
    products = []
    seen_names = set()
    no_new_products_count = 0
    scroll_position = 0
    max_no_new_scrolls = 5
    time.sleep(3)
    
    while no_new_products_count < max_no_new_scrolls:
        scroll_position += 800
        driver.execute_script(f"window.scrollTo(0, {scroll_position});")
        time.sleep(2)
        
        product_cards = driver.find_elements(By.CSS_SELECTOR, "div[data-testid^='store-item']")
        new_products_found = 0
        
        for product in product_cards:
            try:
                name = "N/A"
                
                # Strategy 1: Look for FIRST div with product name
                try:
                    name_divs = product.find_elements(By.CSS_SELECTOR, "div.je.jf.kx.bn, div.jd.je.ke.bn")
                    if name_divs:
                        name_element = name_divs[0].find_element(By.CSS_SELECTOR, "span[data-testid='rich-text']")
                        name = name_element.text.strip()
                except:
                    pass
                
                # Strategy 2: Try h3 tag
                if not name or name == "N/A":
                    try:
                        h3_element = product.find_element(By.CSS_SELECTOR, "h3")
                        name = h3_element.text.strip()
                    except:
                        pass
                
                # Strategy 3: Filter through all rich-text spans
                if not name or name == "N/A":
                    try:
                        rich_text_elements = product.find_elements(By.CSS_SELECTOR, "span[data-testid='rich-text']")
                        
                        for span in rich_text_elements:
                            text = span.text.strip()
                            
                            if not text or len(text) < 4:
                                continue
                            
                            if text.startswith('$'):
                                continue
                            
                            text_check = text.lower().replace(' ', '').replace('.', '')
                            is_size_only = False
                            size_patterns = ['oz', 'ct', 'pk', 'lb', 'in', 'ft', 'ml', 'kg']
                            
                            for unit in size_patterns:
                                if text_check.endswith(unit):
                                    remaining = text_check.replace(unit, '')
                                    if remaining.isdigit():
                                        is_size_only = True
                                        break
                            
                            if not is_size_only:
                                name = text
                                break
                    except:
                        pass
                
                if name in seen_names or name == "N/A" or not name or len(name) < 3:
                    continue
                
                # Extract price
                try:
                    price_element = product.find_element(By.CSS_SELECTOR, "div[data-testid='item-thumbnail-label']")
                    price_text = price_element.text.strip().replace('$', '').replace(',', '')
                    price = float(price_text) if price_text else 0
                except:
                    price = 0
                
                if price > 0 and price <= max_price:
                    try:
                        img_element = product.find_element(By.CSS_SELECTOR, "div[data-testid='item-image'] img")
                        image_url = img_element.get_attribute('src')
                    except:
                        image_url = "N/A"
                    
                    products.append({
                        'Product Name': name,
                        'Price': f"${price:.2f}",
                        'Category': category_name,
                        'Image URL': image_url
                    })
                    
                    seen_names.add(name)
                    new_products_found += 1
                    print(f"      ✓ {name} - ${price:.2f}")
            
            except:
                continue
        
        if new_products_found == 0:
            no_new_products_count += 1
        else:
            no_new_products_count = 0
        
        print(f"   Scroll: {scroll_position}px | New: {new_products_found} | Total: {len(products)}")
    
    return products

def main():
    driver = setup_driver()
    
    try:
        url = "https://www.ubereats.com/store/dollar-tree-25-s-pompano-beach/Nkvbqw14U0eXQ6dqHedLfQ/364bdbab-0d78-5347-9743-a76a1de74b7d"
        print(f"🌐 Opening: {url}")
        driver.get(url)
        time.sleep(5)
        
        scroll_to_load_all_categories(driver)
        
        processed_categories = set()
        total_products = []
        category_count = 0
        
        print(f"\n🎯 Starting to scrape categories...\n")
        
        for attempt in range(70):
            categories = find_all_categories(driver)
            
            if not categories:
                print("\n⚠️ No categories found! Trying to reload...")
                # Try scrolling to reload categories
                driver.execute_script("window.scrollTo(0, 3000);")
                time.sleep(3)
                driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(3)
                categories = find_all_categories(driver)
                
                if not categories:
                    print("❌ Still no categories found after retry. Stopping.")
                    break
            
            category_to_process = None
            for cat in categories:
                if cat['name'] not in processed_categories:
                    category_to_process = cat
                    break
            
            if not category_to_process:
                print(f"\n✅ All categories processed! Total: {len(processed_categories)}")
                break
            
            category_count += 1
            category_name = category_to_process['name']
            
            print(f"\n{'='*70}")
            print(f"📂 Category {category_count}: {category_name}")
            print('='*70)
            
            try:
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", category_to_process['link'])
                time.sleep(2)
                
                category_to_process['link'].click()
                print(f"   ✓ Clicked 'See all' for {category_name}")
                time.sleep(4)
                
                category_products = scrape_products_from_category(driver, category_name)
                total_products.extend(category_products)
                
                print(f"\n   ✅ Extracted {len(category_products)} products from '{category_name}'")
                
                processed_categories.add(category_name)
                
                # Go back to main page
                driver.back()
                print("   ⏳ Waiting for main page to reload...")
                time.sleep(6)  # Longer wait for page to fully reload
                
                # Scroll to re-trigger category loading
                scroll_position = min(category_count * 500, 18000)
                driver.execute_script(f"window.scrollTo(0, {scroll_position});")
                time.sleep(3)
                
                # Scroll back up a bit to reload categories
                scroll_back_position = max(0, scroll_position - 1000)
                driver.execute_script(f"window.scrollTo(0, {scroll_back_position});")
                time.sleep(2)
                
            except Exception as e:
                print(f"   ❌ Error processing '{category_name}': {str(e)}")
                processed_categories.add(category_name)
                # Try to go back if stuck
                try:
                    driver.back()
                    time.sleep(6)
                    # Scroll to refresh
                    driver.execute_script("window.scrollTo(0, 2000);")
                    time.sleep(2)
                except:
                    pass
                continue
        
        if total_products:
            print(f"\n{'='*70}")
            print(f"💾 SAVING RESULTS...")
            print('='*70)
            
            df = pd.DataFrame(total_products)
            
            csv_filename = 'dollar_tree_all_products_FIXED.csv'
            df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
            print(f"✅ CSV saved: {csv_filename}")
            
            try:
                excel_filename = 'dollar_tree_all_products_FIXED.xlsx'
                df.to_excel(excel_filename, index=False, engine='openpyxl')
                print(f"✅ Excel saved: {excel_filename}")
            except Exception as e:
                print(f"⚠️  Excel save failed: {e}")
            
            print(f"\n{'='*70}")
            print(f"📊 FINAL SUMMARY")
            print('='*70)
            print(f"   Total Products: {len(total_products)}")
            print(f"   Total Categories: {len(processed_categories)}")
            print(f"\n   Products by Category:")
            for cat, count in df['Category'].value_counts().items():
                print(f"      • {cat}: {count} products")
        else:
            print("\n❌ No products found under $1.50!")
    
    except Exception as e:
        print(f"\n❌ Critical Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("\n⏳ Closing browser in 10 seconds...")
        time.sleep(10)
        driver.quit()
        print("✅ Scraping Complete!")

if __name__ == "__main__":
    main()