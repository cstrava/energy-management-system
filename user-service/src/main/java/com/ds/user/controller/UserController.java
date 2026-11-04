package com.ds.user.controller;

import com.ds.user.dto.UserRequestDTO;
import com.ds.user.dto.UserResponseDTO;
import com.ds.user.service.UserService;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.Hidden;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import com.ds.user.dto.UserProfileRequestDTO;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import com.ds.user.dto.UserProfileUpdateDTO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.responses.ApiResponse;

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
    @Hidden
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


    @PutMapping("/internal/profiles/{id}")
    @Hidden
    public ResponseEntity<UserResponseDTO> updateClientProfile(
            @Parameter(description = "User profile ID") @PathVariable UUID id,
            @Valid @RequestBody UserProfileUpdateDTO request,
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

        return ResponseEntity.ok(
                userService.updateClientProfile(id, request)
        );
    }

    @DeleteMapping("/internal/profiles/{id}")
    @Hidden
    public ResponseEntity<Void> deleteClientProfile(
            @Parameter(description = "User profile ID") @PathVariable UUID id,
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

        userService.deleteClientProfile(id);

        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "List all user profiles. Requires the ADMIN role.")
    @ApiResponse(responseCode = "200", description = "User profiles returned.",
            useReturnTypeSchema = true)
    @ApiResponse(responseCode = "401", description = "Missing or invalid access token.",
            content = {})
    @ApiResponse(responseCode = "403", description = "The authenticated user is not an administrator.",
            content = {})

    @GetMapping
    public List<UserResponseDTO> getAllUsers() {
        return userService.getAllUsers();
    }

    @GetMapping("/{id}")
    @io.swagger.v3.oas.annotations.Operation(summary = "Get a user profile by ID as an administrator.")
    @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "200", description = "User profile returned.", useReturnTypeSchema = true)
    @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @io.swagger.v3.oas.annotations.responses.ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    public ResponseEntity<UserResponseDTO> getUserById(
            @Parameter(description = "User profile ID") @PathVariable UUID id) {

        return userService.getUserById(id)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    @Hidden
    public ResponseEntity<UserResponseDTO> createUser(
            @RequestBody UserRequestDTO request) {

        UserResponseDTO createdUser =
                userService.createUser(request);

        return ResponseEntity.ok(createdUser);
    }

    @PutMapping("/{id}")
    @Hidden
    public ResponseEntity<UserResponseDTO> updateUser(
            @Parameter(description = "User profile ID") @PathVariable UUID id,
            @RequestBody UserRequestDTO request) {

        return userService.updateUser(id, request)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }

    @DeleteMapping("/{id}")
    @Hidden
    public ResponseEntity<Void> deleteUser(
            @Parameter(description = "User profile ID") @PathVariable UUID id) {

        boolean deleted = userService.deleteUser(id);

        if (!deleted) {
            return ResponseEntity.notFound().build();
        }

        return ResponseEntity.noContent().build();
    }
}