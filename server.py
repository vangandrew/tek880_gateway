import socket
import json

# HOST = socket.gethostbyname(socket.gethostname())
HOST = '127.0.0.1'
PORT = 9090

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # TCP Socket
    server.bind((HOST, PORT))
    server.listen()
    return server

def parse_message34(raw: bytes) -> dict:
    """
    Parse the 36-byte header into a python dictionary
    Message 34 contains the Message Header (36 Bytes), Payload (Length Varies), and CRC (2 Bytes)
    Payload breakdown:
        • Message header – Common header precedes all message types See section 0 for more details.
        • Timestamp reference.
        • Up to 28 pre-logged readings.
        • CRC – A 2-byte cyclic redundancy check is appended to the end of the message.
    """

    crc_bytes = raw[-2:] # Grab the CRC bytes from the HEX String
    body = raw[:-2] # Excludes the CRC bytes
    header = body[:36]
    ts_ref = body[36:42] # Timestamp reference

    if len(header) != 36:
        raise ValueError(f"Header must be 36 bytes long, received {len(header)}")

    # --- Header --- #
    # Build the python dict
    product_type =           header[0]
    hardware_rev =           header[1]
    firmware_rev =           header[2]
    contact_reason =         header[3]
    status_alarms =          header[4]
    status_flags =           header[6]
    modem_strength =         header[7]
    battery_perct =          header[8]
    imei =                   header[9:17].hex() # IMEI stored as Binary Coded Decimal (BCD) in bytes 9-17
    msg_count =              int.from_bytes(header[17:19], "big")
    energy_used =            int.from_bytes(header[19:21], "big")
    try_tickets =            header[21]
    rtc_min =                header[22]
    rtc_sec =                header[23]
    amb_temp =               header[24]
    battery_volt =           int.from_bytes(header[25:27], "big")
    crc =                    header[27:29].hex()
    radar_fw_ver =           header[31]
    flat_surface_indicator = header[32]
    msg_type =               header[33]
    payload_length =         int.from_bytes(header[34:36], "big")

    header_parsed = {
        "product_type": product_type,
        "hardware_revision": hardware_rev,
        "firmware_revision": firmware_rev,
        "contact_reason": contact_reason,
        "status_alarms": status_alarms,
        "status_flags": status_flags,
        "modem_strength": modem_strength,
        "battery_percentage": battery_perct,
        "imei": imei,
        "message_count": msg_count,
        "energy_used": energy_used,
        "try_tickets": try_tickets,
        "rtc_min": rtc_min,
        "rtc_sec": rtc_sec,
        "ambient_temperature": amb_temp,
        "battery_voltage": battery_volt,
        "crc": crc,
        "radar_firmware_version": radar_fw_ver,
        "flat_surface_indicator": flat_surface_indicator,
        "message_type": msg_type,
        "payload_length": payload_length,
    }

    # --- Timestamp Reference --- #
    logger_interval = ts_ref[0]
    year = 2000 + ts_ref[1]
    month = ts_ref[2]
    day = ts_ref[3]
    hour = ts_ref[4]
    minute = ts_ref[5]

    timestamp_ref = {
        "logger_interval_code": logger_interval,
        "year": year,
        "month": month,
        "day": day,
        "hour": hour,
        "minute": minute,
    }

    result = {
        "header": header_parsed,
        "timestamp_ref": timestamp_ref,
        "crc_raw": crc_bytes.hex(),
    }

    return result
    


def crc16_xmodem(data: bytes) -> int:
    """
    Compute CRC-16/XMODEM over data
    Tekelek uses CRC-16/XMODEM with MSB (Most Significant Bit)
    Due to using MSB, we take the byte data and perform XOR on the left most bits
    We always perform 8 "shifts" or operations since there are 8 bits in a byte
    However, note that when shifting left, python can go outside of the 16-slot bracket
    We must override this behavior by introducing the & operator.
    This operator performs a bitwise AND operation. It compares each bit of two numbers and only returns a new number where
    each bit is 1 and only 1. For example, 1 and 1 will output 1, however, 1 and 0 will output 0.
    """
    crc = 0x0000 # CRC value start off at 00000000 00000000 that gets added to the end of the binary message 
    poly = 0x1021
    for byte in data: # For each byte in the data that is received, perform shifting and XOR operation
        # Combination of the XOR bitwise operator "^" and then assigning with "=" sign
        # crc is initialized with 00000000 00000000, we perform XOR operation on the first half of the crc
        crc ^= (byte << 8) # This becomes the new CRC register, << represents shifting left
        # Inner loop that goes through each bit in the byte
        for _ in range(8):
            # This checks if the MSB (Most significant bit) we are on is a 1
            # If yes, we first shift left and then perform XOR with the generator polynomial (0x1021) with the "^" bitwise operator
            if crc & 0x8000: #0x8000 in binary is 1000 0000 0000 0000
                crc = (crc << 1) ^ poly
            # If no, just shift left (drop left most number)
            else:
                crc <<= 1
            crc &= 0xFFFF # This is used to prevent python's behavior of adding additional spots inside of the 16-bit register
    # return the finalized crc (remainder)
    return crc

def receive_tcp_data():
    server = start_server()
    while True:
        conn, addr = server.accept()
        print(f"Connected to {addr}")

        raw_bytes = conn.recv(1024)
        if not raw_bytes:
            print("No data received")
            conn.close()
            continue

        print(f"Raw bytes from client: {raw_bytes}")

        try:
            parsed = parse_message34(raw_bytes)
            print("Parsed message as dict:", parsed)
            print("Parsed message as JSON:", json.dumps(parsed))
            response = b"Got your message, thank you"
        except Exception as e:
            print("Error parsing data:", e)
            response = b"Error when parsing your message"

        conn.send(response)
        conn.close()
        print("Connection closed.")

if __name__ == "__main__":
    print("Starting server...")
    receive_tcp_data()