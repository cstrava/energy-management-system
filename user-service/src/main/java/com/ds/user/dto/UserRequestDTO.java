package com.ds.user.dto;

public record UserRequestDTO(
        String username,
        String password,
        String name,
        String role
) {
}
