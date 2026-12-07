-- Editor-Konfiguration; muss zu sketch.yaml passen.
return {
  board = "esp32:esp32:esp32c3:CDCOnBoot=cdc,PartitionScheme=min_spiffs",
  port = "/dev/ttyACM0",
  baudrate = "115200",
}
