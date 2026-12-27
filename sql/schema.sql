DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, technicians, customers;

CREATE TABLE customers (
  id INT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE,
  do_not_call BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE technicians (id INT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE visits (
  id INT PRIMARY KEY, customer_id INT NOT NULL REFERENCES customers,
  appliance TEXT NOT NULL, visit_date DATE NOT NULL,
  slot TEXT CHECK (slot IN ('09-11','11-13','14-16','16-18')),
  status TEXT NOT NULL);
CREATE TABLE waiting_list (position INT PRIMARY KEY, visit_id INT NOT NULL UNIQUE REFERENCES visits);
CREATE TABLE call_responses (
  id SERIAL PRIMARY KEY, visit_id INT NOT NULL REFERENCES visits,
  attempt INT NOT NULL, key_pressed TEXT, result TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE schedule (
  visit_id INT PRIMARY KEY REFERENCES visits,          -- one booking per visit
  technician_id INT NOT NULL REFERENCES technicians,
  visit_date DATE NOT NULL, slot TEXT NOT NULL,
  status TEXT NOT NULL, reason TEXT NOT NULL,
  UNIQUE (technician_id, visit_date, slot));           -- no double booking
