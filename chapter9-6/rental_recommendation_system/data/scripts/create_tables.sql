-- data/scripts/create_tables.sql

DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS properties;
DROP TABLE IF EXISTS behavior;

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    user_name TEXT,
    age INTEGER,  -- age カラムを追加
    preferences TEXT
);

CREATE TABLE properties (
    property_id INTEGER PRIMARY KEY,
    property_name TEXT,
    area TEXT,
    nearest_station TEXT,
    distance_minutes INTEGER,
    monthly_rent INTEGER,
    layout TEXT,
    age_of_building INTEGER,
    equipment TEXT,
    pets_allowed TEXT,
    features TEXT
);

CREATE TABLE behavior (
    user_id INTEGER,
    property_id INTEGER,
    action TEXT,
    timestamp DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (property_id) REFERENCES properties(property_id)
);