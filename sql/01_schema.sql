CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTO_INCREMENT,
 login VARCHAR(32) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 full_name VARCHAR(100) NOT NULL,
 phone VARCHAR(16) NOT NULL,
 email VARCHAR(120) NOT NULL,
 role VARCHAR(10) NOT NULL DEFAULT 'client' CHECK(role IN ('client','admin'))
);
CREATE TABLE IF NOT EXISTS artworks (
 id INTEGER PRIMARY KEY,
 title VARCHAR(80) NOT NULL UNIQUE,
 image VARCHAR(60) NOT NULL,
 price INTEGER NOT NULL CHECK(price>0)
);
CREATE TABLE IF NOT EXISTS statuses (
 id INTEGER PRIMARY KEY,
 title VARCHAR(40) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS orders (
 id INTEGER PRIMARY KEY AUTO_INCREMENT,
 user_id INTEGER NOT NULL,
 artwork_id INTEGER NOT NULL,
 status_id INTEGER NOT NULL DEFAULT 1,
 pickup DATE NOT NULL,
 payment VARCHAR(30) NOT NULL CHECK(payment IN ('Картой','Наличными')),
 FOREIGN KEY(user_id) REFERENCES users(id),
 FOREIGN KEY(artwork_id) REFERENCES artworks(id),
 FOREIGN KEY(status_id) REFERENCES statuses(id)
);
INSERT IGNORE INTO statuses VALUES (1,'Новый'),(2,'В печати'),(3,'Готов'),(4,'Выдан');
INSERT IGNORE INTO artworks VALUES
(1,'Линия прилива','1.webp',1800),(2,'Солнечный склон','2.webp',2100),
(3,'Полярная ночь','3.webp',1950),(4,'Тёплый ветер','4.webp',2400);
