package com.ds.device.dto;

import java.util.UUID;

public record DeviceResponseDTO(
        UUID id,
        String name,
        String description,
        Double maximumConsumption,
        UUID userId
) {
}