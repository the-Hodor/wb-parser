import time
import json
import random
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

# ===== НАСТРОЙКИ =====
url = "https://www.wildberries.ru/__internal/u-search/exactmatch/ru/common/v18/search?ab_testing=false&appType=1&curr=rub&dest=-1257786&hide_vflags=4294967296&lang=ru&page={}&query=%D0%BF%D0%B0%D0%BB%D1%8C%D1%82%D0%BE+%D0%B8%D0%B7+%D0%BD%D0%B0%D1%82%D1%83%D1%80%D0%B0%D0%BB%D1%8C%D0%BD%D0%BE%D0%B9+%D1%88%D0%B5%D1%80%D1%81%D1%82%D0%B8&resultset=catalog&sort=popular&spp=30&suppressSpellcheck=false"

opts = Options()
opts.add_argument("--start-maximized")
opts.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
wait = WebDriverWait(driver, 10)

items = []
page = 0

# ===== ПАРСИНГ API =====
while True:
    print("page:", page)

    driver.get(url.format(page))

    try:
        raw = wait.until(lambda d: d.find_element(By.TAG_NAME, "pre")).text
        data = json.loads(raw)
    except:
        break

    prods = data.get("products")
    if not prods:
        break

    for p in prods:
        pid = p.get("id")
        sizes = p.get("sizes", [])

        prices = []
        for s in sizes:
            try:
                prices.append(s["price"]["product"])
            except:
                pass

        price = min(prices) / 100 if prices else 0

        items.append({
            "Ссылка на товар": f"https://www.wildberries.ru/catalog/{pid}/detail.aspx",
            "Артикул": pid,
            "Название": p.get("name"),
            "Цена": price,
            "Описание": "",
            "Ссылки на изображения": "",
            "Все характеристики": json.dumps(p, ensure_ascii=False),
            "Название селлера": p.get("supplier"),
            "Ссылка на селлера": "",
            "Размеры": ", ".join([s.get("name") for s in sizes]),
            "Остатки": p.get("totalQuantity"),
            "Рейтинг": p.get("rating"),
            "Количество отзывов": p.get("feedbacks"),
            "Страна": ""
        })

    page += 1


# ===== ФУНКЦИИ =====

def open_block():
    try:
        btn = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, "span.btnDetailText--nrkiv"))
        btn.click()
    except:
        pass


def get_desc():
    for _ in range(20):
        try:
            el = driver.find_element(By.CSS_SELECTOR, "p.descriptionText--Jq9n2")
            txt = el.text.strip()
            if txt:
                return txt
        except:
            pass

        open_block()
        time.sleep(0.5)

    return ""


def get_country():
    try:
        label = wait.until(lambda d: d.find_element(
            By.XPATH,
            "//span[contains(@class,'cellWrapper') and text()='Страна производства']"
        ))
        val = label.find_element(By.XPATH, "./following::div[1]")
        return val.text.strip()
    except:
        return ""


def get_imgs():
    start = time.time()
    imgs = set()

    while time.time() - start < 15:
        try:
            elements = driver.find_elements(By.TAG_NAME, "img")

            for el in elements:
                src = el.get_attribute("src")

                if src and "/big/" in src:
                    imgs.add(src.split("?")[0])

            if len(imgs) >= 5:
                break

        except:
            pass

        time.sleep(0.5)

    return ", ".join(sorted(imgs))


# ===== НОВОЕ: СЕЛЛЕР С ОЖИДАНИЕМ =====
def get_seller():
    for _ in range(15):
        try:
            el = driver.find_element(By.XPATH, "//a[contains(@href,'/brands/')]")
            href = el.get_attribute("href")

            if href:
                if href.startswith("/"):
                    href = "https://www.wildberries.ru" + href
                return href
        except:
            pass

        time.sleep(0.5)

    return ""


# ===== ДОБОР ДАННЫХ =====
for i, p in enumerate(items):
    print(i + 1, "/", len(items))

    try:
        driver.get(p["Ссылка на товар"])

        time.sleep(random.uniform(1, 2))

        driver.execute_script("window.scrollTo(0, 2000);")
        time.sleep(1)

        open_block()

        p["Описание"] = get_desc()
        p["Страна"] = get_country()
        p["Ссылки на изображения"] = get_imgs()
        p["Ссылка на селлера"] = get_seller()

    except:
        continue


driver.quit()


# ===== СОХРАНЕНИЕ =====
if items:
    df = pd.DataFrame(items)
    df.to_excel("all_products.xlsx", index=False)

    filtered = df[
        (df["Рейтинг"] >= 4.5) &
        (df["Страна"].str.strip().str.lower() == "россия") &
        (df["Цена"] <= 10000)
    ]

    filtered.to_excel("filtered_products.xlsx", index=False)

    print("done")
else:
    print("no data")