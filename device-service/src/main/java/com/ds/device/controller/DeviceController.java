
package com.ds.device.controller;

import com.ds.device.dto.DeviceRequestDTO;
import com.ds.device.dto.DeviceResponseDTO;
import com.ds.device.service.DeviceService;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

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
            @RequestParam(required = false) UUID userId,
            @AuthenticationPrincipal Jwt jwt) {

        if (isAdmin(jwt)) {
            if (userId != null) {
                return deviceService.getDevicesByUserId(userId);
            }

            return deviceService.getAllDevices();
        }

        // CLIENT: ignoram filtrul userId transmis de client.
        // Folosim exclusiv UUID-ul din JWT.
        UUID currentUserId = UUID.fromString(jwt.getSubject());

        return deviceService.getDevicesByUserId(currentUserId);
    }

    @GetMapping("/{id}")
    public ResponseEntity<DeviceResponseDTO> getDeviceById(
            @PathVariable UUID id,
            @AuthenticationPrincipal Jwt jwt) {

        return deviceService.getDeviceById(id)
                .map(device -> {

                    if (!isAdmin(jwt)) {
                        UUID currentUserId =
                                UUID.fromString(jwt.getSubject());

                        if (!currentUserId.equals(device.userId())) {
                            throw new ResponseStatusException(
                                    HttpStatus.FORBIDDEN,
                                    "You cannot access this device"
                            );
                        }
                    }

                    return ResponseEntity.ok(device);
                })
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

    private boolean isAdmin(Jwt jwt) {
        return "ADMIN".equals(jwt.getClaimAsString("role"));
    }
}
