-- Only needed if you already have a cabbage database made with the OLD code.
-- Run once:   mysql -u root -p cabbage < migrate_existing_db.sql

-- 1. Averages like 7.5 were being rounded to a whole number because 'rating' was INT.
ALTER TABLE drivers MODIFY rating DECIMAL(4,2) NULL;

-- 2. Make room for hashed passwords (old plain-text passwords keep working and are
--    converted to hashes automatically the next time that driver logs in).
ALTER TABLE drilog MODIFY passwd VARCHAR(255) NULL;
