package main

import (
	"encoding/json"
	"fmt"
	"log"
	"math"
	"math/rand"
	"os"
	"sync"
	"time"
)

type SensorReading struct {
	SensorID   string    `json:"sensor_id"`
	SensorType string    `json:"sensor_type"`
	Value      float64   `json:"value"`
	Unit       string    `json:"unit"`
	Timestamp  time.Time `json:"timestamp"`
}

type SensorConfig struct {
	ID       string
	Type     string
	Unit     string
	MinValue float64
	MaxValue float64
}

var sensors = []SensorConfig{
	{ID: "temp_01", Type: "temperature", Unit: "celsius", MinValue: 15, MaxValue: 35},
	{ID: "hum_01", Type: "humidity", Unit: "percent", MinValue: 30, MaxValue: 90},
	{ID: "pres_01", Type: "pressure", Unit: "hPa", MinValue: 980, MaxValue: 1040},
	{ID: "co2_01", Type: "co2", Unit: "ppm", MinValue: 350, MaxValue: 2000},
}

func generateValue(cfg SensorConfig) float64 {
	val := cfg.MinValue + rand.Float64()*(cfg.MaxValue-cfg.MinValue)
	return math.Round(val*10) / 10
}

func simulateSensor(cfg SensorConfig, wg *sync.WaitGroup, file *os.File, mu *sync.Mutex) {
	defer wg.Done()

	for i := 0; i < 20; i++ {
		reading := SensorReading{
			SensorID:   cfg.ID,
			SensorType: cfg.Type,
			Value:      generateValue(cfg),
			Unit:       cfg.Unit,
			Timestamp:  time.Now(),
		}

		data, err := json.Marshal(reading)
		if err != nil {
			log.Printf("Error marshaling reading: %v", err)
			continue
		}

		mu.Lock()
		_, err = fmt.Fprintln(file, string(data))
		mu.Unlock()
		if err != nil {
			log.Printf("Error writing to file: %v", err)
		}

		interval := time.Duration(500+rand.Intn(1500)) * time.Millisecond
		time.Sleep(interval)
	}
}

func main() {
	rand.Seed(time.Now().UnixNano())

	outputDir := "../data/raw"
	if err := os.MkdirAll(outputDir, 0755); err != nil {
		log.Fatalf("Error creating output directory: %v", err)
	}

	filename := fmt.Sprintf("%s/iot_metrics_%s.json", outputDir, time.Now().Format("20060102_150405"))
	file, err := os.Create(filename)
	if err != nil {
		log.Fatalf("Error creating file: %v", err)
	}
	defer file.Close()

	log.Printf("Writing sensor data to %s", filename)

	var wg sync.WaitGroup
	var mu sync.Mutex

	for _, sensor := range sensors {
		wg.Add(1)
		go simulateSensor(sensor, &wg, file, &mu)
	}

	wg.Wait()
	log.Println("All sensors finished. Data collection complete.")
}
