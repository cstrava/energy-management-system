package com.ds.device.dto;

import java.util.UUID;

public record DeviceRequestDTO(
        String name,
        String description,
        Double maximumConsumption,
        UUID userId
) {
}