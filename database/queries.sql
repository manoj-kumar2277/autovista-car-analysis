-- name: Average price by brand (top 10)
SELECT brand, COUNT(*) AS cars, ROUND(AVG(price_lakh),2) AS avg_price_lakh FROM cars GROUP BY brand ORDER BY avg_price_lakh DESC LIMIT 10;
-- name: Number of cars by fuel type
SELECT fuel, COUNT(*) AS cars FROM cars GROUP BY fuel ORDER BY cars DESC;
-- name: Manual vs Automatic average price
SELECT transmission, COUNT(*) AS cars, ROUND(AVG(price_lakh),2) AS avg_price_lakh FROM cars GROUP BY transmission;
-- name: Top 10 most expensive cars
SELECT name, year, fuel, price_lakh FROM cars ORDER BY price_lakh DESC LIMIT 10;
-- name: Average price by manufacturing year (2012 onwards)
SELECT year, COUNT(*) AS cars, ROUND(AVG(price_lakh),2) AS avg_price_lakh FROM cars WHERE year >= 2012 GROUP BY year ORDER BY year;
-- name: Average kilometres driven by owner type
SELECT owner, COUNT(*) AS cars, ROUND(AVG(km_driven)) AS avg_km FROM cars GROUP BY owner ORDER BY avg_km;
-- name: Brands with the most listings
SELECT brand, COUNT(*) AS listings FROM cars GROUP BY brand ORDER BY listings DESC LIMIT 10;
