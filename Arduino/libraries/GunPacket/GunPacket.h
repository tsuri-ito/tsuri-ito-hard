// GunPacket.h - shared packet definitions (gun <-> dongle). See docs/spec_A_LED2_IMU.md 6.x
#pragma once
#include <stdint.h>

#define GUN_ESPNOW_CHANNEL 1

enum : uint8_t {
  PKT_STATE_IMU = 0x01,   // gun -> dongle, with IMU
  PKT_STATE_BTN = 0x02,   // gun -> dongle, buttons only (method B)
  PKT_LED_CTRL  = 0x10,   // PC -> dongle -> gun
};

enum : uint8_t {
  BTN_TRIGGER = 1 << 0,
  BTN_CALIB   = 1 << 1,
  BTN_LED_SHIFT = 2,      // bits 2-3: current LED mode (LED_OFF/ON/BLINK), so the PC can confirm a command
  BTN_LED_MASK  = 3 << 2,
  BTN_IMU_OK  = 1 << 7,   // status flag: IMU (DMP) is running
};

enum : uint8_t {
  LED_OFF   = 0,
  LED_ON    = 1,   // default at boot (tracking markers)
  LED_BLINK = 2,   // onMs on / offMs off, repeated
  LED_PULSE = 3,   // one flash: dark offMs, lit onMs, then back to the previous mode (mode is not changed)
};

#define GUN_ID_ALL 0xFF

#pragma pack(push, 1)
struct GunState {
  uint8_t  type;      // PKT_STATE_IMU
  uint16_t seq;
  uint8_t  gunId;
  uint8_t  buttons;
  int16_t  quat[4];   // w,x,y,z * 16384
  int16_t  accel[3];
};
struct LedCtrl {
  uint8_t  type;      // PKT_LED_CTRL
  uint8_t  gunId;     // target gun, GUN_ID_ALL = every gun
  uint8_t  mode;      // LED_OFF / LED_ON / LED_BLINK
  uint16_t onMs;      // LED_BLINK only: lit time  (ms)
  uint16_t offMs;     // LED_BLINK only: dark time (ms)
};
#pragma pack(pop)

static_assert(sizeof(GunState) == 19, "GunState size");
static_assert(sizeof(LedCtrl) == 7, "LedCtrl size");
