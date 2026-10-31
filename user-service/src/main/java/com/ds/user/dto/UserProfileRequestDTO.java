
package com.ds.user.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.UUID;

public record UserProfileRequestDTO(

        @NotNull
        UUID userId,

        @NotBlank
        @Size(min = 3, max = 50)
        String username,

        @NotBlank
        String name
) {
}
