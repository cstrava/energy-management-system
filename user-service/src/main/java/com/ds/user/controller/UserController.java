package com.ds.user.controller;

import com.ds.user.dto.UserRequestDTO;
import com.ds.user.dto.UserResponseDTO;
import com.ds.user.service.UserService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import com.ds.user.dto.UserProfileRequestDTO;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;

import com.ds.user.dto.UserProfileRequestDTO;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/users")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }


    @PostMapping("/internal/profiles")
    public ResponseEntity<UserResponseDTO> createClientProfile(
            @Valid @RequestBody UserProfileRequestDTO request,
            @AuthenticationPrincipal Jwt jwt) {

        if (jwt == null
                || !"auth-service".equals(jwt.getSubject())
                || !jwt.getAudience().contains("user-service")
                || !"SERVICE".equals(jwt.getClaimAsString("role"))) {

            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Invalid service token"
            );
        }

        UserResponseDTO createdUser =
                userService.createClientProfile(request);

        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(createdUser);
    }


    @GetMapping
    public List<UserResponseDTO> getAllUsers() {
        return userService.getAllUsers();
    }

    @GetMapping("/{id}")
    public ResponseEntity<UserResponseDTO> getUserById(
            @PathVariable UUID id) {

        return userService.getUserById(id)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public ResponseEntity<UserResponseDTO> createUser(
            @RequestBody UserRequestDTO request) {

        UserResponseDTO createdUser =
                userService.createUser(request);

        return ResponseEntity.ok(createdUser);
    }

    @PutMapping("/{id}")
    public ResponseEntity<UserResponseDTO> updateUser(
            @PathVariable UUID id,
            @RequestBody UserRequestDTO request) {

        return userService.updateUser(id, request)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteUser(
            @PathVariable UUID id) {

        boolean deleted = userService.deleteUser(id);

        if (!deleted) {
            return ResponseEntity.notFound().build();
        }

        return ResponseEntity.noContent().build();
    }
}