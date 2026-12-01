#include <Arduino.h>

// Protocolo inicial: una línea JSON por solicitud y una línea JSON por respuesta.
// No incluye mediciones reales hasta conectar y probar sensores específicos.

void sendError(const char* message) {
  Serial.print("{\"type\":\"ERROR\",\"error\":\"");
  Serial.print(message);
  Serial.println("\"}");
}

void setup() {
  Serial.begin(115200);
}

void loop() {
  if (!Serial.available()) {
    return;
  }

  String line = Serial.readStringUntil('\n');
  line.trim();

  if (line.indexOf("\"type\":\"MEASURE_WEIGHT\"") >= 0) {
    // TODO: reemplazar por una lectura HX711 calibrada.
    sendError("El sensor de peso real no está conectado");
  } else if (line.indexOf("\"type\":\"MEASURE_DISTANCE\"") >= 0) {
    // TODO: reemplazar por HC-SR04 y validar el rango.
    sendError("El sensor de distancia real no está conectado");
  } else if (line.length() > 0) {
    sendError("Comando no reconocido");
  }
}
