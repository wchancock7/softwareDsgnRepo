package com.example.implementation;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

public interface PetRepository extends JpaRepository<PetEntity, Integer> {
    List<PetEntity> findAllByStatusIn(List<String> statuses);
}