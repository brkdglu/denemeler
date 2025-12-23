import random
import uuid
import datetime

def random_date(start, end):
    return start + datetime.timedelta(
        seconds=random.randint(0, int((end - start).total_seconds())))

def generate_inserts(count=1000):
    airports = ['JFK', 'LHR', 'IST', 'DXB', 'FRA', 'CDG', 'AMS', 'SIN']
    statuses = ['Boarded', 'CheckedIn', 'Security', 'Gate', 'NoShow']
    
    with open('data.sql', 'w') as f:
        print("Generating data.sql...")
        f.write("-- Dummy Data\n")
        
        for _ in range(count):
            key = str(uuid.uuid4())
            flight_key = f"FL_{random.randint(100, 999)}_{random.choice(airports)}"
            from_airport = random.choice(airports)
            to_airport = random.choice(airports)
            final_destination = random.choice(airports)
            pnr = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=6))
            num_legs = random.randint(1, 3)
            status = random.choice(statuses)
            profile = random.randint(1, 5)
            
            now = datetime.datetime.now()
            checked_in = random_date(now - datetime.timedelta(days=1), now)
            boarded = checked_in + datetime.timedelta(minutes=random.randint(30, 180))
            
            # Format times for SQL (YYYY-MM-DD HH:MM:SS)
            # Ignite often accepts standard SQL timestamp strings
            
            values = (
                f"'{key}'",
                f"'{flight_key}'",
                f"'{from_airport}'",
                f"'{to_airport}'",
                f"'{final_destination}'",
                f"'{pnr}'",
                str(num_legs),
                f"'{status}'",
                str(profile),
                f"'{checked_in.strftime('%Y-%m-%d %H:%M:%S')}'",
                "CURRENT_TIMESTAMP", # TDASPASSEDAT
                f"'{boarded.strftime('%Y-%m-%d %H:%M:%S')}'",
                f"'WS_{random.randint(1, 50)}'", # CHECKINWS
                str(random.randint(1, 5)), # TERMINALZONEID
                str(random.randint(1000, 9999)), # DEVICEID
                f"'GATE_{random.randint(1, 20)}'" # GATEWS
            )
            
            sql = f"INSERT INTO PASSENGER VALUES ({', '.join(values)});\n"
            f.write(sql)
            
    print(f"Generated {count} records in data.sql")

if __name__ == "__main__":
    generate_inserts()
