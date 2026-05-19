import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pandas import read_excel, to_datetime
from numpy import cumsum, select

# Настройки визуализации
sns.set_style("whitegrid")
OUTPUT_DIR = "images"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_and_preprocess_data(orders_path, products_path):
    """Загрузка и базовая предобработка данных."""
    if not os.path.exists(orders_path) or not os.path.exists(products_path):
        raise FileNotFoundError(f"Файлы {orders_path} или {products_path} не найдены.")
        
    orders = read_excel(orders_path)
    products = read_excel(products_path)
    
    df = orders.merge(products, on="product_id", how="left")
    df = df.dropna(subset=["level1", "level2"])
    df["accepted_at"] = to_datetime(df["accepted_at"])
    df["revenue"] = df["price"] * df["quantity"]
    df["margin_rub"] = (df["price"] - df["cost_price"]) * df["quantity"]
    return df

def analyze_sales_by_category(df):
    """Анализ продаж по категориям и сохранение графика."""
    sales = (
        df.groupby("level1", as_index=False)
          .agg(total_quantity=("quantity", "sum"))
          .sort_values("total_quantity", ascending=False)
    )
    
    plt.figure(figsize=(12, 8))
    sns.barplot(data=sales, y="level1", x="total_quantity", hue="level1", palette="viridis", legend=False)
    plt.title("Продажи по категориям (кол-во шт.)")
    plt.xlabel("Количество проданных штук")
    plt.ylabel("Категория")
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/sales_by_category.png")
    plt.close()
    return sales

def analyze_promo_share(df, category_name="Сыры"):
    """Анализ доли промо-продаж в конкретной категории."""
    cat_df = df[df["level1"] == category_name].copy()
    cat_df["is_promo"] = cat_df["price"] != cat_df["regular_price"]
    
    promo_share = (
        cat_df.groupby("is_promo", as_index=False)
              .agg(quantity=("quantity", "sum"))
    )
    promo_share["share"] = promo_share["quantity"] / promo_share["quantity"].sum()
    
    plt.figure(figsize=(8, 8))
    plt.pie(
        promo_share.sort_values("is_promo")["quantity"],
        labels=["Обычная цена", "Промо"],
        autopct="%.1f%%",
        startangle=90,
        colors=sns.color_palette("pastel")
    )
    plt.title(f"Доля промо-продаж в категории «{category_name}»")
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/promo_share_{category_name.lower()}.png")
    plt.close()
    return promo_share

def analyze_margin(df):
    """Анализ маржинальности по категориям."""
    margin = (
        df.groupby("level1", as_index=False)
          .agg(revenue=("revenue", "sum"),
               margin_rub=("margin_rub", "sum"))
    )
    margin["margin_pct"] = margin["margin_rub"] / margin["revenue"] * 100
    
    # График маржи в рублях
    plt.figure(figsize=(12, 8))
    sns.barplot(data=margin.sort_values("margin_rub"), y="level1", x="margin_rub", hue="level1", palette="magma", legend=False)
    plt.title("Абсолютная маржа по категориям (руб.)")
    plt.xlabel("Маржа, руб.")
    plt.ylabel("Категория")
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/margin_rub.png")
    plt.close()
    
    # График маржи в %
    plt.figure(figsize=(12, 8))
    sns.barplot(data=margin.sort_values("margin_pct"), y="level1", x="margin_pct", hue="level1", palette="magma", legend=False)
    plt.title("Относительная маржа по категориям (%)")
    plt.xlabel("Маржа, %")
    plt.ylabel("Категория")
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/margin_pct.png")
    plt.close()
    
    return margin

def abc_analysis(data, value_col):
    """Классический ABC-анализ."""
    data = data.sort_values(value_col, ascending=False).copy()
    data["cum_share"] = cumsum(data[value_col]) / data[value_col].sum()
    data["abc"] = select(
        [data["cum_share"] <= 0.8, data["cum_share"] <= 0.95],
        ["A", "B"],
        default="C"
    )
    return data

def run_full_analysis():
    # 1. Загрузка
    df = load_and_preprocess_data("orders.xlsx", "products.xlsx")
    
    # 2. Категории
    sales_cat = analyze_sales_by_category(df)
    print("\n--- Топ категорий по продажам ---")
    print(sales_cat.head())
    
    # 3. Средний чек
    target_date = "2022-01-13"
    df_day = df[df["accepted_at"].dt.date == to_datetime(target_date).date()]
    avg_check = df_day.groupby("order_id")["revenue"].sum().mean()
    print(f"\nСредний чек за {target_date}: {avg_check:.2f} руб.")
    
    # 4. Промо
    promo = analyze_promo_share(df)
    print("\n--- Анализ промо (Сыры) ---")
    print(promo)
    
    # 5. Маржа
    margin = analyze_margin(df)
    print("\n--- Маржинальность по категориям ---")
    print(margin.sort_values("margin_pct", ascending=False))
    
    # 6. ABC-анализ
    abc_base = df.groupby(["level1", "level2"], as_index=False).agg(
        quantity=("quantity", "sum"),
        revenue=("revenue", "sum")
    )
    abc_qty = abc_analysis(abc_base, "quantity")[["level1", "level2", "abc"]].rename(columns={"abc": "abc_qty"})
    abc_rev = abc_analysis(abc_base, "revenue")[["level1", "level2", "abc"]].rename(columns={"abc": "abc_rev"})
    
    abc_final = abc_base.merge(abc_qty, on=["level1", "level2"]).merge(abc_rev, on=["level1", "level2"])
    abc_final["abc_total"] = abc_final["abc_qty"] + abc_final["abc_rev"]
    
    print("\n--- Результаты ABC-анализа (Топ-10 по выручке) ---")
    print(abc_final.sort_values("revenue", ascending=False).head(10))
    
    # Сохранение итоговой таблицы ABC с кодировкой utf-8-sig для Excel
    abc_final.to_csv(f"{OUTPUT_DIR}/abc_analysis_results.csv", index=False, encoding='utf-8-sig')
    print(f"\nАнализ завершен. Результаты сохранены в папку '{OUTPUT_DIR}'.")

if __name__ == "__main__":
    run_full_analysis()
