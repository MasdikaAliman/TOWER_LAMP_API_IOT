import logging
import re
import threading
import serial.tools.list_ports as stl
import serial
from queue import Queue
import time
import requests



class SerialCom:
    def __init__(self, baud_rate, com_port, timeout=1, hold_duration=2, port=None):
        self.lock = threading.Lock()
        self.metal_detected = False
        self.danger_detected = False
        self.previous_state = False
        self.last_data_time = 0
        self.serial_port = com_port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.serial_obj: serial.Serial = None
        self.data_queue = Queue()  # Use a queue for thread-safe communication
        self.stop_event = threading.Event()  # Event to signal the thread to stop
        self.serial_thread = None  # Initialize thread as None
        self.hold_duration = hold_duration
        self.logger = logging.getLogger(f'FaceRecognitionLogger_{port}')  # Use the provided logger or fallback
        self.logger.info("Initializing SerialCom device")



    def find_by_vid_pid(self,vid=None, pid=None):
        ports = serial.tools.list_ports.comports()

        for port in ports:
            if vid and pid:
                if port.vid == vid and port.pid == pid:
                    return port.device

            # fallback: description match
            if "Arduino" in port.description or "CH340" in port.description:
                return port.device

        return None

    def is_connected(self) -> bool:
        return self.serial_obj is None or not self.serial_obj.is_open

    def get_com_port(self):
        # ports = stl.comports()
        port = self.find_by_vid_pid(vid=0x1A86, pid=0x7523)
        print(f"Device: {port}\n")
        return port

        # for port in ports:
        #     print(f"Device: {port.device}\nDescription: {port.description}\nSerial Number: {port.serial_number}")
        #     return port.device

        # self.logger.info("Error, no serial port available.")
        # return None

    def open(self):
        if self.serial_port is None:
            self.serial_port = self.get_com_port()  # Get the port if not already set
            # self.serial_port = 'COM9'
        if self.serial_port:
            try:
                self.serial_obj = serial.Serial(self.serial_port, self.baud_rate, timeout=self.timeout)
                self.logger.info(f"Opened serial port {self.serial_port}")

                # Start the thread only after the serial port is opened
                if self.serial_thread is None or not self.serial_thread.is_alive():
                    self.stop_event.clear()  # Clear the stop event before starting
                    self.serial_thread = threading.Thread(target=self.read_data_continuous)
                    self.serial_thread.start()  # Ensure the thread is started
            except serial.SerialException as e:
                print(f"Error, failed to open serial port {self.serial_port}: {e}")
                self.logger.info(f"Error, failed to open serial port {self.serial_port}: {e}")

    def _close_serial(self):
        try:
            if self.serial_obj:
                self.serial_obj.close()
        except:
            pass
        self.serial_obj = None

    def close(self):
        # Set the stop event and join the thread only if it was started
        self.stop_event.set()
        if self.serial_thread is not None:  # Check if the thread was created
            self.serial_thread.join()  # Wait for the thread to finish
            print("Serial thread has been joined.")
        if self.serial_obj and self.serial_obj.is_open:
            try:
                self.serial_obj.close()
                print(f"Closed serial port {self.serial_port}.")
            except serial.SerialException as e:
                self.logger.info(f"Failed to close serial port {self.serial_port}: {e}")

    def attempt_reconnect(self):
        try:
            self.logger.info("Attempting serial reconnect...")
            self.serial_obj = serial.Serial(
                self.serial_port,
                self.baud_rate,
                timeout=self.timeout
            )
            self.logger.info("Serial reconnected successfully.")
        except serial.SerialException:
            self.logger.warning("Reconnect failed.")

    def read_data_continuous(self):
        """Thread function to continuously read data and update the queue."""
        while not self.stop_event.is_set():
            if self.serial_obj is None or not self.serial_obj.is_open:
                self.logger.info("Serial port is not open. Attempting to reconnect...")
                self.attempt_reconnect()
                time.sleep(1)  # Wait before retrying
                continue

            try:
                # data_str = self.serial_obj.read_until()  # Read until \r\n or another delimiter
                data_str = self.serial_obj.readline().decode('utf-8').strip()
                current_time = time.time()
                if (current_time - self.last_data_time) > self.hold_duration:
                    self.metal_detected = False
                    self.danger_detected = False
                if not re.fullmatch("[0-1],[0-1]", data_str):
                    continue
                main_trigger, danger_trigger = data_str.split(",")
                print(f"Main Trigger: {main_trigger}, Danger Trigger: {danger_trigger}")
                # with self.lock:
                #     if main_trigger == '1':
                #         self.metal_detected = True
                #         self.last_data_time = current_time
                #     if danger_trigger == '1':
                #         self.danger_detected = True
                #         self.last_data_time = current_time

                with self.lock:
                    if main_trigger == '1' or danger_trigger == '1':
                        self.metal_detected = True
                        self.last_data_time = current_time
                        self.danger_detected = True



                time.sleep(0.1)

            except (serial.SerialException, OSError) as e:
                self.logger.warning(f"Serial disconnected: {e}")
                self.logger.info("Reconnect in read_data_continuous() ...")
                self._close_serial()

    def get_triggers(self):
        with self.lock:
            return {
                "metal_detected": self.metal_detected,
                "danger_detected": self.danger_detected
            }

    def write_data(self, message: str):
        if self.serial_obj:
            text = message.strip()
            text = text.replace("\r", "").replace("\n", "")
            text = (text + "\n").encode()
            self.serial_obj.write(text)

    def get_latest_data(self):
        """Non-blocking method to retrieve the latest data from the queue."""
        try:
            # Get data from the queue without blocking
            return self.data_queue.get_nowait()
        except Exception:
            return None  # Return None if no data is available

    def read_data(self):
        """Legacy method for compatibility."""
        latest_data = self.get_latest_data()
        if latest_data:
            self.last_data_time = time.time()  # Update the time when data was received
            # print(f"Data retrieved from queue: {latest_data.decode('utf-8').strip()}")
            # return True  # Return True when data is received

            # For IO Module from metal gate microcontroller
            # Convert to True/False (assuming data '1' means True and '0' means False)
            # metal_detected = bool(latest_data.strip())
            # # Debouncing: Check if the state has changed from the previous state
            # if metal_detected != self.previous_state:
            #     self.previous_state = metal_detected  # Update the previous state
            #     return metal_detected  # Return the new state (True/False)

            # New for LDR Microcontroller
            data_str = latest_data
            # print(data_str)
            if data_str == '1':
                self.previous_state = True  # Light ON
                return True
            else:
                self.previous_state = False  # Light OFF
                return False

        # Check if the time since the last data is within the hold duration
        if self.last_data_time and (time.time() - self.last_data_time) < self.hold_duration:
            return self.previous_state  # Still within the hold duration

        return False  # Return False if no data is in the queue


def test_run_work(stop_event):
    serial_com = SerialCom(
        baud_rate=115200,
        com_port='COM14'
    )
    serial_com.open()
    try:
        while not stop_event.is_set():
            serial_com.write_data("0")
            time.sleep(2)
            serial_com.write_data("1")
            time.sleep(2)

            # is_metal_detected = serial_com.read_data()
            # serial_com.read_data_continuous()
            # is_danger_detected, is_metal_detected = serial_com.get_triggers()
            # print(is_danger_detected, is_metal_detected)

            # if is_danger_detected["metal_detected"]:
            #     is_metal_detected = True
            # else:
            #     is_metal_detected = False
            #     print("is_metal_detected = ", is_metal_detected)
            #     print("Metal Detected at", time.time())
    except Exception as e:
        print(f"An error occurred in the main loop: {e}")
    except KeyboardInterrupt:
        serial_com.close()


if __name__ == "__main__":
    stop_event = threading.Event()
    t = threading.Thread(target=test_run_work, args=(stop_event,))
    t.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Main stopping...")
        stop_event.set()
        t.join()
        print("Program exited cleanly")