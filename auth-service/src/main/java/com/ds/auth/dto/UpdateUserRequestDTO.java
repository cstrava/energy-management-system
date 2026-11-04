
package com.ds.auth.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record UpdateUserRequestDTO(
        @NotBlank
        @Size(min = 3, max = 50)
        @Schema(description = "Account login name")
        String username,

        @NotBlank
        @Schema(description = "Display name")
        String name
) {
}
