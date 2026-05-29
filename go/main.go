package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"log"
	"math"
	"math/rand"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"
)

const (
	batchSize    = 10
	flushTimeout = 5 * time.Second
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

func simulateSensor(cfg SensorConfig, readings chan<- SensorReading, done <-chan struct{}) {
	for {
		select {
		case <-done:
			return
		default:
			reading := SensorReading{
				SensorID:   cfg.ID,
				SensorType: cfg.Type,
				Value:      generateValue(cfg),
				Unit:       cfg.Unit,
				Timestamp:  time.Now(),
			}

			readings <- reading

			interval := time.Duration(500+rand.Intn(1500)) * time.Millisecond
			time.Sleep(interval)
		}
	}
}

func batchWriter(readings <-chan SensorReading, filename string, wg *sync.WaitGroup) {
	defer wg.Done()

	file, err := os.Create(filename)
	if err != nil {
		log.Fatalf("Error creating file: %v", err)
	}
	defer file.Close()

	writer := bufio.NewWriter(file)
	buffer := make([]SensorReading, 0, batchSize)
	ticker := time.NewTicker(flushTimeout)
	defer ticker.Stop()

	flush := func() {
		if len(buffer) == 0 {
			return
		}
		for _, r := range buffer {
			data, err := json.Marshal(r)
			if err != nil {
				log.Printf("Error marshaling: %v", err)
				continue
			}
			fmt.Fprintln(writer, string(data))
		}
		writer.Flush()
		log.Printf("Flushed %d records to %s", len(buffer), filename)
		buffer = buffer[:0]
	}

	for {
		select {
		case r, ok := <-readings:
			if !ok {
				flush()
				return
			}
			buffer = append(buffer, r)
			if len(buffer) >= batchSize {
				flush()
			}
		case <-ticker.C:
			flush()
		}
	}
}

func main() {
	rand.Seed(time.Now().UnixNano())

	outputDir := "../data/raw"
	if err := os.MkdirAll(outputDir, 0755); err != nil {
		log.Fatalf("Error creating output directory: %v", err)
	}

	filename := fmt.Sprintf("%s/iot_metrics_%s.json", outputDir, time.Now().Format("20060102_150405"))
	log.Printf("Writing sensor data to %s", filename)

	readings := make(chan SensorReading, 100)
	done := make(chan struct{})

	var wg sync.WaitGroup
	wg.Add(1)
	go batchWriter(readings, filename, &wg)

	var sensorWg sync.WaitGroup
	for _, sensor := range sensors {
		sensorWg.Add(1)
		go func(s SensorConfig) {
			defer sensorWg.Done()
			simulateSensor(s, readings, done)
		}(sensor)
	}

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM)

	go func() {
		sig := <-sigCh
		log.Printf("Received signal %v, initiating graceful shutdown...", sig)
		close(done)
	}()

	sensorWg.Wait()
	close(readings)
	wg.Wait()

	log.Println("Shutdown complete. All data flushed.")
}
