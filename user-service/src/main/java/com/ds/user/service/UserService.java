package com.ds.user.service;

import com.ds.user.dto.UserRequestDTO;
import com.ds.user.dto.UserResponseDTO;
import com.ds.user.entity.User;
import com.ds.user.repository.UserRepository;
import org.springframework.stereotype.Service;
import com.ds.user.dto.UserProfileRequestDTO;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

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
                request.password(),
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
                    user.setPassword(request.password());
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

        user.setUsername(request.username());
        user.setName(request.name());
        user.setRole("CLIENT");

        User savedUser = userRepository.save(user);

        return toResponseDTO(savedUser);
    }

}