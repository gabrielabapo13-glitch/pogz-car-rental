CREATE TABLE IF NOT EXISTS cars(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT NOT NULL,price INTEGER NOT NULL CHECK(price>0),photo BLOB,photo_type TEXT);
CREATE TABLE IF NOT EXISTS bookings(ref TEXT PRIMARY KEY,car INTEGER NOT NULL REFERENCES cars(id),start_date TEXT NOT NULL,end_date TEXT NOT NULL,customer TEXT NOT NULL,contact TEXT NOT NULL,total INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending','Approved','Rejected')));
CREATE INDEX IF NOT EXISTS booking_dates ON bookings(car,start_date,end_date,status);
CREATE TRIGGER IF NOT EXISTS prevent_overlap BEFORE INSERT ON bookings WHEN NEW.status IN ('Pending','Approved') AND EXISTS(SELECT 1 FROM bookings WHERE car=NEW.car AND status IN ('Pending','Approved') AND start_date<NEW.end_date AND end_date>NEW.start_date) BEGIN SELECT RAISE(ABORT,'Vehicle unavailable'); END;
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,expires INTEGER NOT NULL);
