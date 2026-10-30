package com.ds.auth.dto;

import java.util.UUID;

public record LoginResponseDTO(
        String token,
        String tokenType,
        UUID userId,
        String username,
        String role
) {
}