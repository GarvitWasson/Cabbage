-- CABBAGE database setup
-- Run once:   mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS cabbage CHARACTER SET utf8mb4;
USE cabbage;

-- One row per driver
CREATE TABLE IF NOT EXISTS drivers (
    name      VARCHAR(20)   NOT NULL PRIMARY KEY,
    status    CHAR(4)       NOT NULL,          -- 'free' or 'busy'
    location  VARCHAR(20)   NOT NULL,
    requests  VARCHAR(20)   NULL,              -- destination of the pending request (one at a time)
    dest      VARCHAR(20)   NULL,              -- destination of the ride in progress
    rating    DECIMAL(4,2)  NULL,              -- average customer rating (1-10)
    exp       INT           NULL               -- number of rides completed
);

-- Login details. 'passwd' stores a salted hash, never the real password.
CREATE TABLE IF NOT EXISTS drilog (
    name    VARCHAR(20)  NOT NULL PRIMARY KEY,
    passwd  VARCHAR(255) NULL
);

-- Each driver also gets a history table called <name>_rec
-- (start VARCHAR(20), end VARCHAR(20), rating INT). The program creates it
-- automatically when a driver registers.
