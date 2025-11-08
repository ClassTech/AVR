
"""
AVR COMPETITION - DEXI DRONE APRILTAG SCANNER
USB Camera Edition with Full Documentation

HARDWARE REQUIREMENTS:
1. Raspberry Pi 4 or 5 (with Raspbian OS installed)
2. USB Webcam (Logitech C270 recommended, any UVC camera works)
3. NeoPixel LED Strip (WS2812B or SK6812, 60 LEDs/meter)
4. Power supply for Raspberry Pi

WIRING DIAGRAM:
USB Camera:
  - Plug into any USB port on Raspberry Pi (USB 3.0 blue port preferred)

NeoPixel LED Strip (cut to 12-16 LEDs, about 8-10 inches):
  - RED wire    → Raspberry Pi Pin 2 or 4 (5V power)
  - DATA wire   → Raspberry Pi Pin 12 (GPIO 18)
  - BLACK wire  → Raspberry Pi Pin 6 (Ground) or any GND pin

INSTALLATION COMMANDS (run these in terminal):
  sudo apt update && sudo apt upgrade
  sudo apt-get install python3-opencv libatlas-base-dev
  pip3 install opencv-python
  pip3 install pupil-apriltags
  pip3 install adafruit-circuitpython-neopixel
  sudo pip3 install rpi_ws281x

COMPETITION MISSION:
- Scan AprilTags on Ramps (IDs 1, 2, or 3)
- Light up LED strip in corresponding color:
  * Tag 1 = RED LED
  * Tag 2 = BLUE LED
  * Tag 3 = GREEN LED
- Hold color so team can see it and coordinate
- Optional: Flash LED for +2 bonus points per tag
"""

# Import required libraries
import cv2                  # OpenCV - for camera capture and image processing
import numpy as np          # NumPy - for numerical operations on images
from pupil_apriltags import Detector  # AprilTag detection library
import time                 # For timing and delays
import board                # Raspberry Pi board pinout definitions
import neopixel             # NeoPixel LED control library

# ============================================================================
# SECTION 1: LED STRIP CONFIGURATION
# ============================================================================
# These settings control the NeoPixel LED strip behavior

LED_PIN = board.D18         # GPIO 18 (Physical Pin 12) - This is the data pin
                            # DO NOT CHANGE unless you wire to different GPIO pin

NUM_LEDS = 12               # Number of LEDs on your strip (adjust if you cut more/less)
                            # Recommended: 12-16 LEDs for good visibility
                            # If you cut 16 LEDs, change this to 16

BRIGHTNESS = 0.8            # LED brightness from 0.0 (off) to 1.0 (max bright)
                            # 0.8 = 80% brightness - bright enough to see across field
                            # Can adjust with 'b' key during operation

# Initialize the NeoPixel strip object
# auto_write=False means we manually call .show() to update LEDs (more efficient)
pixels = neopixel.NeoPixel(LED_PIN, NUM_LEDS, brightness=BRIGHTNESS, auto_write=False)

# ============================================================================
# SECTION 2: COMPETITION APRILTAG COLOR MAPPING
# ============================================================================
# These are the official competition rules for tag-to-color mapping
# DO NOT CHANGE - these match the competition field setup

APRILTAG_COLORS = {
    1: (255, 0, 0),      # Tag ID 1 → RED LED (Red Ramp, Red Sphero, Red Dumpster)
    2: (0, 0, 255),      # Tag ID 2 → BLUE LED (Blue Ramp, Blue Sphero, Blue Dumpster)
    3: (0, 255, 0),      # Tag ID 3 → GREEN LED (Green Ramp, Green Sphero, Green Dumpster)
}
# RGB color format: (Red value 0-255, Green value 0-255, Blue value 0-255)
# Example: (255, 0, 0) = full red, no green, no blue = RED

# ============================================================================
# SECTION 3: LED CONTROL FUNCTIONS
# ============================================================================
# These functions control the physical LED strip on the drone

def set_led_color(r, g, b):
    """
    Set all LEDs on the strip to the same color
    
    Parameters:
        r (int): Red value (0-255)
        g (int): Green value (0-255)
        b (int): Blue value (0-255)
    
    Example: set_led_color(255, 0, 0) turns all LEDs red
    """
    pixels.fill((r, g, b))  # Fill all LEDs with this color
    pixels.show()            # Update the physical LEDs (send signal)

def turn_off_led():
    """
    Turn off all LEDs on the strip (set to black/off)
    Used when no tags are detected
    """
    pixels.fill((0, 0, 0))  # (0, 0, 0) = black = off
    pixels.show()            # Update physical LEDs

def flash_led(r, g, b, times=5, duration=0.15):
    """
    Flash the LED strip on and off - earns +2 bonus points in competition!
    
    Parameters:
        r, g, b: RGB color values (0-255)
        times: How many flashes (default 5)
        duration: How long each flash/pause lasts in seconds (default 0.15)
    
    Competition bonus: Flashing shows stronger communication between drones
    """
    for _ in range(times):              # Repeat 'times' number of flashes
        pixels.fill((r, g, b))          # Turn LEDs on to color
        pixels.show()
        time.sleep(duration)            # Wait (LED stays on)
        pixels.fill((0, 0, 0))          # Turn LEDs off
        pixels.show()
        time.sleep(duration)            # Wait (LED stays off)
    
    # After flashing, leave LED on so team can see the color
    pixels.fill((r, g, b))
    pixels.show()

def rainbow_startup():
    """
    Show a rainbow animation on startup - indicates system is working
    Cycles through red, orange, yellow, green, blue, purple
    """
    colors = [(255, 0, 0),      # Red
              (255, 127, 0),    # Orange
              (255, 255, 0),    # Yellow
              (0, 255, 0),      # Green
              (0, 0, 255),      # Blue
              (75, 0, 130)]     # Purple
    
    for color in colors:        # Show each color briefly
        pixels.fill(color)
        pixels.show()
        time.sleep(0.1)         # 0.1 second per color
    
    turn_off_led()              # Turn off after animation

# ============================================================================
# SECTION 4: USB CAMERA INITIALIZATION
# ============================================================================
# This section opens the USB camera and configures it

print("=" * 70)
print("INITIALIZING USB CAMERA...")
print("=" * 70)

# Open the first USB camera (index 0)
# If you have multiple cameras, try index 1, 2, etc.
# To check available cameras: ls /dev/video* in terminal
cap = cv2.VideoCapture(0)

# TROUBLESHOOTING: If camera doesn't open:
# 1. Try cap = cv2.VideoCapture(1) or VideoCapture(2)
# 2. Check camera is plugged in: lsusb (should show camera)
# 3. Check permissions: ls -l /dev/video0
# 4. Make sure no other program is using camera

# Configure camera resolution and frame rate
# These are safe defaults that work with most cameras
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)   # Width in pixels
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)  # Height in pixels
cap.set(cv2.CAP_PROP_FPS, 30)            # Frames per second

# Check if camera opened successfully
if not cap.isOpened():
    print("=" * 70)
    print("ERROR: COULD NOT OPEN CAMERA!")
    print("=" * 70)
    print("TROUBLESHOOTING STEPS:")
    print("1. Check USB camera is plugged into Raspberry Pi")
    print("2. Try running: ls /dev/video*")
    print("   You should see /dev/video0 or similar")
    print("3. Try different camera index:")
    print("   Change line: cap = cv2.VideoCapture(0)")
    print("   To: cap = cv2.VideoCapture(1) or VideoCapture(2)")
    print("4. Check camera with: v4l2-ctl --list-devices")
    print("=" * 70)
    exit(1)  # Exit program if camera fails

print("✓ Camera opened successfully!")

# Read actual camera settings (may differ from what we requested)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))    # Actual width
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))  # Actual height
fps = int(cap.get(cv2.CAP_PROP_FPS))              # Actual frame rate
print(f"Camera settings: {width}x{height} pixels @ {fps} FPS")

# ============================================================================
# SECTION 5: APRILTAG DETECTOR CONFIGURATION
# ============================================================================
# Configure the AprilTag detection algorithm

print("Initializing AprilTag detector...")

# Create detector object with optimized settings for Raspberry Pi
at_detector = Detector(
    families="tag36h11",        # Tag family - DO NOT CHANGE (competition standard)
    nthreads=2,                 # Use 2 CPU threads (good for Raspberry Pi 4/5)
    quad_decimate=2.0,          # Reduce image resolution by 2x for speed
                                # Higher = faster but less accurate (try 3.0 if too slow)
    quad_sigma=0.0,             # Gaussian blur (0 = none, good for clear images)
    refine_edges=1,             # Refine tag edges (1 = yes, improves accuracy)
    decode_sharpening=0.25,     # Sharpen before decoding (helps with blur)
    debug=0                     # Debug mode (0 = off, 1 = on for troubleshooting)
)

# NOTE: If detection is too slow on Raspberry Pi:
# - Increase quad_decimate to 3.0 or 4.0
# - Reduce camera resolution to 320x240
# - Reduce camera FPS to 15

# ============================================================================
# SECTION 6: CAMERA CALIBRATION PARAMETERS
# ============================================================================
# These parameters help estimate distance to AprilTags
# They define the camera's intrinsic properties (lens characteristics)

# For a proper calibration, you'd use a checkerboard pattern and OpenCV
# For now, we use rough estimates that work "good enough" for most webcams

fx = width      # Focal length in X direction (pixels)
                # Rough estimate: approximately equal to image width
                
fy = width      # Focal length in Y direction (pixels)
                # Usually same as fx for most webcams
                
cx = width / 2  # Principal point X (optical center X coordinate)
                # Usually in the center of the image
                
cy = height / 2 # Principal point Y (optical center Y coordinate)
                # Usually in the center of the image

camera_params = [fx, fy, cx, cy]  # Bundle into list for detector

# NOTE: These are estimates! For better distance accuracy:
# - Use proper camera calibration (OpenCV checkerboard calibration)
# - But for tag ID detection, these estimates work fine

# ============================================================================
# SECTION 7: APRILTAG PHYSICAL SIZE
# ============================================================================
# This is the real-world size of your printed AprilTags

tag_size = 0.10  # Tag size in METERS (not inches!)
                 # 4 inches = 0.10 meters (approximately)
                 # MEASURE YOUR ACTUAL TAGS and update this value
                 # Measure only the BLACK SQUARE, not the white border

# How to measure:
# 1. Print AprilTag
# 2. Measure BLACK SQUARE ONLY with ruler (ignore white border)
# 3. Convert to meters: inches / 39.37 = meters
# Example: 4 inches / 39.37 = 0.1016 meters ≈ 0.10 meters

# ============================================================================
# SECTION 8: STARTUP SEQUENCE
# ============================================================================
# Show startup animation and print system information

print("Initializing LED system...")
rainbow_startup()  # Show rainbow animation (LEDs work!)
time.sleep(0.5)    # Brief pause

# Print welcome message and instructions
print("=" * 70)
print("AVR COMPETITION - DEXI DRONE APRILTAG SCANNER")
print("USB Camera Edition - Simple & Reliable")
print("=" * 70)
print(f"\nHARDWARE STATUS:")
print(f"  Camera: {width}x{height} pixels")
print(f"  NeoPixel Strip: {NUM_LEDS} LEDs at {int(BRIGHTNESS*100)}% brightness")
print(f"  Tag size: {tag_size}m ({tag_size * 39.37:.1f} inches)")
print("\nAPRILTAG → LED COLOR MAPPING:")
print("  Tag 1 → RED LED    (Red Ramp/Sphero/Dumpster)")
print("  Tag 2 → BLUE LED   (Blue Ramp/Sphero/Dumpster)")
print("  Tag 3 → GREEN LED  (Green Ramp/Sphero/Dumpster)")
print("\nKEYBOARD CONTROLS:")
print("  'f' - Toggle LED flashing mode (+2 bonus points in competition)")
print("  'b' - Cycle brightness (50% → 80% → 100%)")
print("  's' - Save current frame as image file")
print("  'q' - Quit program")
print("\nCOMPETITION TIPS:")
print("  - Call out to referee: 'DEXI scanning AprilTag' when starting")
print("  - Press 'f' for flashing mode to earn +2 bonus points")
print("  - LED will hold color for 2 seconds after tag disappears")
print("  - All 3 tags earn 3 points each (9 points + 6 bonus = 15 total)")
print("=" * 70)
print("\nSTARTING DETECTION... (Press 'q' to quit)\n")

# ============================================================================
# SECTION 9: STATE TRACKING VARIABLES
# ============================================================================
# These variables track the current state of the system

current_tag_id = None       # Which tag ID we're currently seeing (1, 2, or 3)
current_color = None        # Current RGB color tuple (255, 0, 0) etc.
last_detection_time = 0     # Timestamp of last tag detection (seconds)
HOLD_TIME = 2.0             # How long to keep LED on after tag disappears (seconds)
flash_mode = False          # Is flashing mode enabled? (toggle with 'f' key)
brightness_levels = [0.5, 0.8, 1.0]  # Available brightness levels (50%, 80%, 100%)
brightness_index = 1        # Current brightness index (starts at 80%)
frame_count = 0             # Total frames processed (for FPS display)

# ============================================================================
# SECTION 10: MAIN DETECTION LOOP
# ============================================================================
# This is the main program loop that runs continuously

try:  # try-except block ensures cleanup happens even if error occurs
    
    while True:  # Infinite loop - runs until 'q' is pressed
        
        # ====================================================================
        # STEP 1: CAPTURE FRAME FROM CAMERA
        # ====================================================================
        ret, frame = cap.read()  # Read one frame from camera
        # ret = True if frame captured successfully, False if error
        # frame = the actual image (numpy array of pixels)
        
        if not ret:  # If frame capture failed
            print("ERROR: Failed to grab frame from camera!")
            print("Camera may have disconnected or encountered an error")
            break  # Exit the loop
        
        frame_count += 1  # Increment frame counter
        
        # ====================================================================
        # STEP 2: CONVERT IMAGE TO GRAYSCALE
        # ====================================================================
        # AprilTag detection works on grayscale images (faster and more reliable)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # OpenCV uses BGR format (Blue-Green-Red), we convert to grayscale
        
        # ====================================================================
        # STEP 3: DETECT APRILTAGS IN THE IMAGE
        # ====================================================================
        tags = at_detector.detect(
            gray,                      # Input grayscale image
            estimate_tag_pose=True,    # Calculate 3D position/orientation
            camera_params=camera_params,  # Use our camera calibration
            tag_size=tag_size          # Physical size of tags in meters
        )
        # Returns a list of detected tags (empty list if none found)
        # Each tag has: tag_id, corners, center, pose_t (position), pose_R (rotation)
        
        # ====================================================================
        # STEP 4: PROCESS DETECTED TAGS
        # ====================================================================
        if len(tags) > 0:  # If we found at least one tag
            
            # Use the first detected tag (closest/most visible)
            tag = tags[0]
            tag_id = tag.tag_id  # Get the tag's ID number
            
            # Check if this is a valid competition tag (1, 2, or 3)
            if tag_id in APRILTAG_COLORS:
                
                # Only update if new tag OR if enough time has passed
                # This prevents flickering when tag briefly disappears
                if current_tag_id != tag_id or time.time() - last_detection_time > 0.5:
                    
                    # Update current state
                    current_tag_id = tag_id
                    current_color = APRILTAG_COLORS[tag_id]
                    
                    # Activate LED in the appropriate color
                    if flash_mode:  # If flashing mode is enabled (bonus points!)
                        flash_led(current_color[0], current_color[1], current_color[2])
                        print(f"✓ TAG {tag_id} DETECTED! LED FLASHING: RGB{current_color} 🎉 +2 BONUS POINTS!")
                    else:  # Normal solid color mode
                        set_led_color(current_color[0], current_color[1], current_color[2])
                        print(f"✓ TAG {tag_id} DETECTED! LED SOLID: RGB{current_color}")
                
                # Update timestamp of last detection
                last_detection_time = time.time()
                
            else:  # Tag detected but not competition tag (1, 2, or 3)
                print(f"⚠ WARNING: Tag {tag_id} detected (not competition tag 1/2/3)")
                print(f"   Competition only uses tags 1, 2, and 3")
            
            # ================================================================
            # STEP 5: DRAW VISUALIZATION ON VIDEO FEED
            # ================================================================
            # Draw bounding boxes and labels on all detected tags
            for t in tags:  # Loop through all detected tags
                
                # Draw green bounding box around tag
                for idx in range(len(t.corners)):
                    # Draw line from corner to corner
                    cv2.line(frame, 
                            tuple(t.corners[idx-1].astype(int)),  # Start point
                            tuple(t.corners[idx].astype(int)),    # End point
                            (0, 255, 0),  # Color: green (BGR format)
                            2)            # Line thickness: 2 pixels
                
                # Draw red dot at center of tag
                center = tuple(t.center.astype(int))  # Convert to integer tuple
                cv2.circle(frame, center, 5, (0, 0, 255), -1)
                # center = position, 5 = radius, (0,0,255) = red, -1 = filled
                
                # Display tag ID number above the tag
                cv2.putText(frame, f"TAG {t.tag_id}",
                           (center[0] - 30, center[1] - 20),  # Position (x, y)
                           cv2.FONT_HERSHEY_SIMPLEX,          # Font type
                           0.8,                               # Font scale
                           (0, 255, 0),                       # Color: green
                           2)                                 # Thickness
                
                # Display distance to tag (if available)
                if t.pose_t is not None:  # If 3D position was calculated
                    # Calculate distance using Pythagorean theorem
                    # sqrt(x² + y² + z²)
                    distance = np.linalg.norm(t.pose_t)
                    cv2.putText(frame, f"{distance:.2f}m",
                               (center[0] - 25, center[1] + 25),
                               cv2.FONT_HERSHEY_SIMPLEX,
                               0.6,
                               (255, 0, 0),  # Color: blue
                               2)
        
        else:  # No tags detected in this frame
            
            # Check if we should turn off LED (after HOLD_TIME seconds)
            if time.time() - last_detection_time > HOLD_TIME:
                if current_tag_id is not None:  # If LED is currently on
                    turn_off_led()
                    print("No tags detected - LED OFF")
                    current_tag_id = None    # Clear current tag
                    current_color = None     # Clear current color
        
        # ====================================================================
        # STEP 6: DISPLAY STATUS OVERLAY ON VIDEO
        # ====================================================================
        if current_tag_id is not None and current_color is not None:
            # LED is currently active - show status
            
            # Map color tuple to color name for display
            color_names = {(255,0,0): "RED", (0,0,255): "BLUE", (0,255,0): "GREEN"}
            status = f"Tag {current_tag_id} - {color_names.get(current_color, '?')} LED"
            
            if flash_mode:
                status += " (FLASH +2pts)"  # Show bonus points indicator
            
            # Draw status text at top of screen
            cv2.putText(frame, status,
                       (10, 30),  # Position: near top-left
                       cv2.FONT_HERSHEY_SIMPLEX,
                       0.7,       # Font scale
                       (0, 255, 255),  # Color: cyan (very visible)
                       2)         # Thickness
            
            # Draw colored rectangle showing current LED color
            color_bgr = (current_color[2], current_color[1], current_color[0])
            # Convert RGB to BGR for OpenCV display
            cv2.rectangle(frame, (10, 45), (50, 85), color_bgr, -1)  # Filled
            cv2.rectangle(frame, (10, 45), (50, 85), (255, 255, 255), 2)  # White border
            
        else:
            # No tag currently detected - show scanning message
            cv2.putText(frame, "SCANNING FOR APRILTAGS...",
                       (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX,
                       0.7,
                       (255, 255, 255),  # Color: white
                       2)
        
        # Display approximate frame rate
        if frame_count % 30 == 0:  # Update every 30 frames
            cv2.putText(frame, f"FPS: ~{fps}",
                       (width - 100, 30),
                       cv2.FONT_HERSHEY_SIMPLEX,
                       0.5,
                       (200, 200, 200),  # Light gray
                       1)
        
        # Display keyboard controls at bottom
        cv2.putText(frame, "f=flash | b=bright | s=save | q=quit",
                   (10, height - 10),
                   cv2.FONT_HERSHEY_SIMPLEX,
                   0.4,
                   (200, 200, 200),
                   1)
        
        # ====================================================================
        # STEP 7: SHOW VIDEO WINDOW
        # ====================================================================
        cv2.imshow("DEXI Drone - AprilTag Scanner (USB Camera)", frame)
        
        # ====================================================================
        # STEP 8: HANDLE KEYBOARD INPUT
        # ====================================================================
        key = cv2.waitKey(1) & 0xFF  # Wait 1ms for keypress
        # & 0xFF extracts only the last 8 bits (handles different systems)
        
        if key == ord('q'):  # 'q' key = quit program
            print("\nQuitting program...")
            break  # Exit the while loop
            
        elif key == ord('f'):  # 'f' key = toggle flashing mode
            flash_mode = not flash_mode  # Toggle between True and False
            status = "ENABLED" if flash_mode else "DISABLED"
            print(f"\n>>> FLASH MODE {status} (+2 bonus points per tag!) <<<\n")
            
        elif key == ord('b'):  # 'b' key = cycle brightness
            # Move to next brightness level (cycles through list)
            brightness_index = (brightness_index + 1) % len(brightness_levels)
            pixels.brightness = brightness_levels[brightness_index]
            
            # If LED is currently on, update it with new brightness
            if current_color:
                set_led_color(current_color[0], current_color[1], current_color[2])
            
            print(f"Brightness set to {int(brightness_levels[brightness_index]*100)}%")
            
        elif key == ord('s'):  # 's' key = save current frame
            # Create filename with timestamp
            filename = f"apriltag_frame_{int(time.time())}.jpg"
            cv2.imwrite(filename, frame)  # Save image to disk
            print(f"Frame saved: {filename}")

# ============================================================================
# SECTION 11: CLEANUP AND SHUTDOWN
# ============================================================================
# This runs when program ends (either 'q' pressed or error occurred)
finally:
    print("\nShutting down...")
    turn_off_led()           # Turn off LEDs
    cap.release()            # Release camera (stop using it)
    cv2.destroyAllWindows()  # Close all OpenCV windows
    print("Camera and LEDs shut down successfully")
    print("Program ended")

