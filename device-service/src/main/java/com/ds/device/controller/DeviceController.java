
package com.ds.device.controller;

import com.ds.device.dto.DeviceRequestDTO;
import com.ds.device.dto.DeviceResponseDTO;
import com.ds.device.service.DeviceService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/devices")
public class DeviceController {

    private final DeviceService deviceService;

    public DeviceController(DeviceService deviceService) {
        this.deviceService = deviceService;
    }

    @GetMapping
    public List<DeviceResponseDTO> getAllDevices(
            @RequestParam(required = false) UUID userId) {

        if (userId != null) {
            return deviceService.getDevicesByUserId(userId);
        }

        return deviceService.getAllDevices();
    }

    @GetMapping("/{id}")
    public ResponseEntity<DeviceResponseDTO> getDeviceById(
            @PathVariable UUID id) {

        return deviceService.getDeviceById(id)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public ResponseEntity<DeviceResponseDTO> createDevice(
            @RequestBody DeviceRequestDTO request) {

        DeviceResponseDTO createdDevice =
                deviceService.createDevice(request);

        return ResponseEntity.ok(createdDevice);
    }

    @PutMapping("/{id}")
    public ResponseEntity<DeviceResponseDTO> updateDevice(
            @PathVariable UUID id,
            @RequestBody DeviceRequestDTO request) {

        return deviceService.updateDevice(id, request)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteDevice(
            @PathVariable UUID id) {

        boolean deleted = deviceService.deleteDevice(id);

        if (!deleted) {
            return ResponseEntity.notFound().build();
        }

        return ResponseEntity.noContent().build();
    }
}
