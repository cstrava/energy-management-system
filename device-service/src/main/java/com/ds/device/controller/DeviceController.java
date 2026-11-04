
package com.ds.device.controller;

import com.ds.device.dto.DeviceRequestDTO;
import com.ds.device.dto.DeviceResponseDTO;
import com.ds.device.service.DeviceService;

import org.springframework.http.HttpStatus;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.Hidden;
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

    @PutMapping("/internal/unassign/{userId}")
    @Hidden
    public ResponseEntity<Void> unassignUserDevices(
            @PathVariable UUID userId,
            @AuthenticationPrincipal Jwt jwt) {

        if (jwt == null
                || !"auth-service".equals(jwt.getSubject())
                || !jwt.getAudience().contains("device-service")
                || !"SERVICE".equals(jwt.getClaimAsString("role"))) {

            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Invalid service token"
            );
        }

        deviceService.unassignDevicesByUserId(userId);

        return ResponseEntity.noContent().build();
    }

    @GetMapping
    @Operation(summary = "List devices. Administrators can filter by owner. Clients see only their own devices.")
    @ApiResponse(responseCode = "200", description = "Device list returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    public List<DeviceResponseDTO> getAllDevices(
            @Parameter(description = "Optional owner ID for administrators. Ignored for client accounts.")
            @RequestParam(required = false) UUID userId,
            @AuthenticationPrincipal Jwt jwt) {

        if (isAdmin(jwt)) {
            if (userId != null) {
                return deviceService.getDevicesByUserId(userId);
            }

            return deviceService.getAllDevices();
        }

        UUID currentUserId = UUID.fromString(jwt.getSubject());

        return deviceService.getDevicesByUserId(currentUserId);
    }

    @GetMapping("/{id}")
    @Operation(summary = "Get a device as its owner or as an administrator.")
    @ApiResponse(responseCode = "200", description = "Device returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    public ResponseEntity<DeviceResponseDTO> getDeviceById(
            @Parameter(description = "Device ID") @PathVariable UUID id,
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
    @Operation(summary = "Create a device as an administrator. Set userId to null to leave it unassigned.")
    @ApiResponse(responseCode = "200", description = "Created device returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "422", description = "The specified owner does not exist.", content = {})
    @ApiResponse(responseCode = "503", description = "Owner verification is unavailable.", content = {})
    public ResponseEntity<DeviceResponseDTO> createDevice(
            @RequestBody DeviceRequestDTO request,
            @AuthenticationPrincipal Jwt jwt) {

        DeviceResponseDTO createdDevice =
                deviceService.createDevice(request, jwt.getTokenValue());

        return ResponseEntity.ok(createdDevice);
    }

    @PutMapping("/{id}")
    @Operation(summary = "Replace device details and change or remove its owner as an administrator.")
    @ApiResponse(responseCode = "200", description = "Updated device returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    @ApiResponse(responseCode = "422", description = "The specified owner does not exist.", content = {})
    @ApiResponse(responseCode = "503", description = "Owner verification is unavailable.", content = {})
    public ResponseEntity<DeviceResponseDTO> updateDevice(
            @Parameter(description = "Device ID") @PathVariable UUID id,
            @RequestBody DeviceRequestDTO request,
            @AuthenticationPrincipal Jwt jwt) {

        return deviceService.updateDevice(id, request, jwt.getTokenValue())
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @DeleteMapping("/{id}")
    @Operation(summary = "Delete a device as an administrator.")
    @ApiResponse(responseCode = "204", description = "Deletion completed.", content = {})
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    public ResponseEntity<Void> deleteDevice(
            @Parameter(description = "Device ID") @PathVariable UUID id) {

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
