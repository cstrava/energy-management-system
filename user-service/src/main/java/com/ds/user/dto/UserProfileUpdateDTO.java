
package com.ds.user.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record UserProfileUpdateDTO(

        @NotBlank
        @Size(min = 3, max = 50)
        String username,

        @NotBlank
        String name

) {
}
