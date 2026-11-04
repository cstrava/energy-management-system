package com.ds.auth.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import jakarta.validation.constraints.NotBlank;

public record LoginRequestDTO(
        @Schema(description = "Account login name")
        @NotBlank String username,
        @Schema(description = "Account password")
        @NotBlank String password
) {
}