package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"os"
	"strings"
	"sync"
	"testing"
)

func TestGenerateValue(t *testing.T) {
	cfg := SensorConfig{ID: "test", Type: "temperature", Unit: "celsius", MinValue: 15, MaxValue: 35}
	for i := 0; i < 100; i++ {
		val := generateValue(cfg)
		if val < 15 || val > 35 {
			t.Errorf("generateValue() = %f; want between 15 and 35", val)
		}
	}
}

func countLines(data []byte) int {
	scanner := bufio.NewScanner(bytes.NewReader(data))
	count := 0
	for scanner.Scan() {
		if strings.TrimSpace(scanner.Text()) != "" {
			count++
		}
	}
	return count
}

func parseRecords(data []byte) ([]SensorReading, error) {
	var records []SensorReading
	scanner := bufio.NewScanner(bytes.NewReader(data))
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" {
			continue
		}
		var r SensorReading
		if err := json.Unmarshal([]byte(line), &r); err != nil {
			return nil, err
		}
		records = append(records, r)
	}
	return records, scanner.Err()
}

func TestBatchWriterFlushesOnChannelClose(t *testing.T) {
	tmpFile := t.TempDir() + "/test_output.json"
	readings := make(chan SensorReading, 10)
	var wg sync.WaitGroup

	wg.Add(1)
	go batchWriter(readings, tmpFile, &wg)

	for i := 0; i < 5; i++ {
		readings <- SensorReading{
			SensorID:   "test_01",
			SensorType: "temperature",
			Value:      22.5,
			Unit:       "celsius",
		}
	}
	close(readings)
	wg.Wait()

	data, err := os.ReadFile(tmpFile)
	if err != nil {
		t.Fatalf("Failed to read output file: %v", err)
	}

	lines := countLines(data)
	if lines != 5 {
		t.Errorf("Expected 5 lines, got %d", lines)
	}
}

func TestBatchWriterBatchSize(t *testing.T) {
	tmpFile := t.TempDir() + "/test_batch.json"
	readings := make(chan SensorReading, 20)
	var wg sync.WaitGroup

	wg.Add(1)
	go batchWriter(readings, tmpFile, &wg)

	for i := 0; i < 10; i++ {
		readings <- SensorReading{
			SensorID:   "test_01",
			SensorType: "temperature",
			Value:      22.5,
			Unit:       "celsius",
		}
	}
	close(readings)
	wg.Wait()

	data, err := os.ReadFile(tmpFile)
	if err != nil {
		t.Fatalf("Failed to read output file: %v", err)
	}

	records, err := parseRecords(data)
	if err != nil {
		t.Fatalf("Failed to parse records: %v", err)
	}
	if len(records) != 10 {
		t.Errorf("Expected 10 records, got %d", len(records))
	}
}

func TestSensorConfigRanges(t *testing.T) {
	for _, s := range sensors {
		val := generateValue(s)
		if val < s.MinValue || val > s.MaxValue {
			t.Errorf("%s generateValue() = %f; want [%f, %f]",
				s.ID, val, s.MinValue, s.MaxValue)
		}
	}
}
