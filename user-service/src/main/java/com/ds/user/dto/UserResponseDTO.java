package com.ds.user.dto;

import java.util.UUID;

public record UserResponseDTO(
        UUID id,
        String username,
        String name,
        String role
) {
}