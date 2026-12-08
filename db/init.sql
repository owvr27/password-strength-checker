-- Schema for the password strength checker data store.
-- NOTE: passwords are never stored. Only a dictionary of common passwords
-- (for the "is it common?" check) and anonymous aggregate counters.

CREATE TABLE IF NOT EXISTS common_passwords (
    password TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS check_stats (
    level TEXT PRIMARY KEY,
    count INTEGER NOT NULL DEFAULT 0
);

INSERT INTO check_stats (level, count) VALUES
    ('weak', 0), ('medium', 0), ('strong', 0)
ON CONFLICT (level) DO NOTHING;

-- Seed common passwords (lowercased).
INSERT INTO common_passwords (password) VALUES
('123456'),('password'),('123456789'),('12345678'),('12345'),('qwerty'),
('abc123'),('password1'),('111111'),('123123'),('admin'),('letmein'),
('welcome'),('monkey'),('dragon'),('master'),('sunshine'),('princess'),
('football'),('shadow'),('superman'),('michael'),('654321'),('1234'),
('1234567890'),('000000'),('iloveyou'),('trustno1'),('starwars'),
('password123'),('qwerty123'),('admin123'),('root'),('toor'),('passw0rd'),
('p@ssw0rd'),('1q2w3e4r'),('qazwsx'),('login'),('solo'),('batman'),
('access'),('hello'),('charlie'),('donald'),('password!'),('123qwe')
ON CONFLICT (password) DO NOTHING;
