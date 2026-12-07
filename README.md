# 🥬 CABBAGE – Cab Service Platform

A command-line cab booking simulator written in **Python** with a **MySQL** back end.
Customers can find and book nearby drivers; drivers can register, log in, accept or decline
requests, end rides and build up a rating. Made as a Class XII Computer Science (083)
project for the CBSE AISSCE practical, session 2025-26.

![Main menu](screenshots/main-menu.png)

## Features

**For customers**
- Search for drivers by keyword (`Nagar` finds *Tilak Nagar*, *Uttam Nagar* …)
- See each driver's average rating and number of rides
- Book a driver for a destination

**For drivers**
- Register (age is checked for 18+ and is never stored) and log in
- Accept or decline the pending request – a driver gets **one request at a time**
- A `busy` status blocks new requests during a ride
- End a ride and record the customer's rating (1–10); average rating and experience update automatically
- View ride history, change location, edit details or terminate the account

## Tech stack

| Part | Used |
|------|------|
| Front end | Python 3.9+ (terminal) |
| Back end | MySQL 5.7 / 8.x |
| Connector | `mysql-connector-python` |

## Getting started

### 1. Requirements
- [Python 3.9 or newer](https://www.python.org/downloads/)
- [MySQL Server](https://dev.mysql.com/downloads/mysql/) running on your computer

### 2. Get the code
```bash
git clone https://github.com/<your-username>/cabbage.git
cd cabbage
```

### 3. Install the connector
```bash
pip install -r requirements.txt
```

### 4. Create the database
```bash
mysql -u root -p < schema.sql
```
*(Upgrading a database created with the old version? Run `mysql -u root -p cabbage < migrate_existing_db.sql` once.)*

### 5. Run it
```bash
python cabbage.py
```
The program asks for your MySQL password when it starts. To skip the prompt, or to use a
different user/host, set environment variables first:

| Variable | Default |
|----------|---------|
| `CABBAGE_DB_HOST` | `localhost` |
| `CABBAGE_DB_USER` | `root` |
| `CABBAGE_DB_PASSWORD` | *(asks when starting)* |
| `CABBAGE_DB_NAME` | `cabbage` |

Windows (PowerShell): `$env:CABBAGE_DB_PASSWORD="your-password"`
Mac/Linux: `export CABBAGE_DB_PASSWORD="your-password"`

## How to try it

1. Choose **4 – Register to become a driver** and create two drivers in the same location.
2. Choose **1 – Book a cab**, enter that location, pick a driver, give a destination.
3. Choose **3 – Driver login** as that driver → **1 – Accept the request**.
4. Press **Enter** (or space) at the driver menu to end the ride and enter a rating.
5. Choose **2 – See nearby drivers** to see the updated rating and ride count.

| Booking | Driver menu |
|---------|-------------|
| ![Book a cab](screenshots/book-a-cab.png) | ![Driver menu](screenshots/driver-menu.png) |

## Database design

- `drivers` – name (PK), status, location, requests, dest, rating, exp
- `drilog` – name (PK), passwd (salted PBKDF2 hash)
- `<name>_rec` – one ride-history table per driver: start, end, rating

The full report with code walkthrough is in [`docs/Project_Report.pdf`](docs/Project_Report.pdf).

## Project structure

```
cabbage/
├── cabbage.py               # the whole application
├── schema.sql               # creates the database and tables
├── migrate_existing_db.sql  # upgrade script for databases made with the old code
├── requirements.txt
├── docs/Project_Report.pdf  # project report
├── screenshots/
├── LICENSE
└── README.md
```

## Known limitations

- No customer accounts or login; anyone can book
- No fare estimate, route or GPS tracking
- No police verification / licence details for drivers
- No spam protection for booking requests
- Locations are plain text and must match exactly when booking

## Authors

Garvit Wasson, Daizy Sharma, Aniket – Oxford Senior Secondary School, Vikaspuri, New Delhi.
Guided by Mr. Diwakar Mishra.

## License

[MIT](LICENSE)
