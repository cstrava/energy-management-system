package com.ds.device.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import java.util.UUID;

public record DeviceRequestDTO(
        @Schema(description = "Device name")
        String name,
        @Schema(description = "Device description")
        String description,
        @Schema(description = "Maximum energy consumption per UTC hour, in kWh")
        Double maximumConsumption,
        @Schema(description = "Owner account ID. Use null to leave the device unassigned.")
        UUID userId
) {
}