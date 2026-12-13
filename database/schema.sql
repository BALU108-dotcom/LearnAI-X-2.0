CREATE DATABASE IF NOT EXISTS learnai_x CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'learnai_user'@'localhost' IDENTIFIED BY 'CHANGE_THIS_PASSWORD';
GRANT ALL PRIVILEGES ON learnai_x.* TO 'learnai_user'@'localhost';
FLUSH PRIVILEGES;
USE learnai_x;
-- SQLAlchemy creates and updates the application tables on startup.
-- Tables: users, goals, skills, study_sessions, courses.
