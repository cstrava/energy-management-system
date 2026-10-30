
package com.ds.auth.dto;

import java.util.UUID;

public record RegisterResponseDTO(
        UUID userId,
        String username,
        String name,
        String role
) {
}
