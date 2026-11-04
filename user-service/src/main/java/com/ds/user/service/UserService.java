
package com.ds.user.service;

import com.ds.user.dto.UserRequestDTO;
import com.ds.user.dto.UserResponseDTO;
import com.ds.user.dto.UserProfileRequestDTO;
import com.ds.user.entity.User;
import com.ds.user.repository.UserRepository;

import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import com.ds.user.dto.UserProfileUpdateDTO;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

@Service
public class UserService {

    private final UserRepository userRepository;

    public UserService(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    private UserResponseDTO toResponseDTO(User user) {
        return new UserResponseDTO(
                user.getId(),
                user.getUsername(),
                user.getName(),
                user.getRole()
        );
    }

    public List<UserResponseDTO> getAllUsers() {
        return userRepository.findAll()
                .stream()
                .map(this::toResponseDTO)
                .toList();
    }

    public Optional<UserResponseDTO> getUserById(UUID id) {
        return userRepository.findById(id)
                .map(this::toResponseDTO);
    }

    public UserResponseDTO createUser(UserRequestDTO request) {

        User user = new User(
                request.username(),
                request.name(),
                request.role()
        );

        User savedUser = userRepository.save(user);

        return toResponseDTO(savedUser);
    }

    public Optional<UserResponseDTO> updateUser(
            UUID id,
            UserRequestDTO request) {

        return userRepository.findById(id)
                .map(user -> {

                    user.setUsername(request.username());
                    user.setName(request.name());
                    user.setRole(request.role());

                    User savedUser = userRepository.save(user);

                    return toResponseDTO(savedUser);
                });
    }

    public boolean deleteUser(UUID id) {

        if (!userRepository.existsById(id)) {
            return false;
        }

        userRepository.deleteById(id);
        return true;
    }

    public UserResponseDTO createClientProfile(
            UserProfileRequestDTO request) {

        User user = new User();

        user.setId(request.userId());
        user.setUsername(request.username());
        user.setName(request.name());
        user.setRole("CLIENT");

        User savedUser = userRepository.save(user);

        return toResponseDTO(savedUser);
    }


    public UserResponseDTO updateClientProfile(
            UUID id,
            UserProfileUpdateDTO request) {

        User user = userRepository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "User not found"
                ));

        if (!"CLIENT".equals(user.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Only CLIENT profiles can be edited"
            );
        }

        user.setUsername(request.username());
        user.setName(request.name());

        User savedUser = userRepository.saveAndFlush(user);

        return toResponseDTO(savedUser);
    }

    public void deleteClientProfile(UUID userId) {

        User user = userRepository.findById(userId)
                .orElse(null);

        if (user == null) {
            return;
        }

        if (!"CLIENT".equals(user.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Only CLIENT profiles can be deleted"
            );
        }

        userRepository.delete(user);
    }

}
