#include "esp_camera.h"
#include <WiFi.h>

// ==========================================
// การตั้งค่าขา Pin สำหรับบอร์ด AI Thinker ESP32-CAM
// ==========================================

#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

WiFiServer server(80);

void handleStream(WiFiClient &client) {
  client.println("HTTP/1.1 200 OK");
  client.println("Content-Type: multipart/x-mixed-replace; boundary=frame");
  client.println();

  while (client.connected()) {
    camera_fb_t * fb = esp_camera_fb_get();
    if (!fb) {
      Serial.println("Camera capture failed");
      delay(10);
      continue;
    }

    // ส่งเฟรมภาพ JPEG ไปยัง Python
    client.printf("--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %lu\r\n\r\n", fb->len);
    client.write(fb->buf, fb->len);
    client.print("\r\n");
    
    esp_camera_fb_return(fb); // คืนหน่วยความจำทันที
    
    // 🔥 ใส่กลับเข้ามาเป็น 5 มิลลิวินาที: ป้องกันบอร์ดล่ม (assert failed) แต่ยังลื่นไหลสุดๆ เหมือนเดิม
    delay(5); 
  }
}

void setup() {
  Serial.begin(115200);
  Serial.println();

  // กำหนดค่าเริ่มต้นของกล้อง
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  
  // โหมด Safe & Fast: บังคับให้ใช้ขนาดภาพที่ลื่นและกินแรมน้อย ไม่ค้างชัวร์
  config.frame_size = FRAMESIZE_VGA;  // 640x480 ชัดกำลังดีสำหรับจับคู่ภาพปาก/มือ
  config.jpeg_quality = 15;           // บีบอัดไฟล์ให้เล็กลงเพื่อส่งข้อมูลได้เร็วขึ้นเยอะ
  config.fb_count = 1;                // ใช้ 1 เฟรมเพื่อความเสถียรสูงสุด ไม่แย่งแรมระบบไร้สาย

  // เริ่มเปิดใช้งานกล้อง
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x\n", err);
    return;
  }

  // เริ่มเชื่อมต่อ Wi-Fi
  Serial.print("Connecting to Wi-Fi...");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWi-Fi Connected!");

  // เริ่มต้น Server
  server.begin();

  Serial.print("Copy this link to your browser: http://");
  Serial.println(WiFi.localIP());
}

void loop() {
  WiFiClient client = server.available();
  if (client) {
    while (client.connected() && client.available()) {
      String line = client.readStringUntil('\n');
      if (line == "\r") {
        break;
      }
    }
    handleStream(client);
  }
}
