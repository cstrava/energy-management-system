
package com.ds.auth.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record RegisterRequestDTO(

        @NotBlank
        @Size(min = 3, max = 50)
        @Schema(description = "Account login name")
        String username,

        @NotBlank
        @Size(min = 8, max = 100)
        @Schema(description = "Account password")
        String password,

        @NotBlank
        @Schema(description = "Display name")
        String name
) {
}
