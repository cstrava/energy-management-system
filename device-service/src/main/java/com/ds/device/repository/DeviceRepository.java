
package com.ds.device.repository;

import com.ds.device.entity.Device;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.UUID;

public interface DeviceRepository extends JpaRepository<Device, UUID> {

    List<Device> findByUserId(UUID userId);

    @Modifying
    @Query("""
        UPDATE Device d
        SET d.userId = null
        WHERE d.userId = :userId
    """)
    int unassignDevicesByUserId(@Param("userId") UUID userId);
}
