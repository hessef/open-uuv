# ===========================================================================
# This code has a variety of functions to support the encoding of data and
# the creation of packets in compliance with the NATO JANUS Protocol (ANEP-87).
# ===========================================================================

import sys
import numpy as np

#list of prime numbers, accounting for length of 272 at most
primes = [2,3,5,7,11,13,17]

#array to represent shift registers
registers = [0,0,0,0,0,0,0,0]

#=====JANUS PROTOCOL CONSTANTS=====
#generator functions
g1 = [1,1,0,1,0,1,1,1,1]
g2 = [1,0,0,0,1,1,1,0,1]

#constants based on ANEP-87 Section 2.1.6
alpha = 2
Q = 13
K = 3

#generator matrices
G = np.array(  [[1,1,1,1,1,1,1,1,1,1,1,1],
                [2,4,8,3,6,12,11,9,5,10,7,1],
                [4,3,12,9,10,1,4,3,12,9,10,1]])
P = np.zeros(((156),(1+alpha)),dtype=np.uint8)
#==================================

#test data
test_i = [[0,0,0,0,0,0,1,0,0,0,0,1,0,0,0,0]]
test_o = [[0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0]]

def BuildP():
    """
    Function documentation goes here
    """

    global P

    for i in range(len(P)):
        P[i][1] = (abs(i/Q) + 1) % Q
        P[i][2] = i % Q

def GenerateFHSequence(length):
    """
    This function generates a frequency hopper (FH) sequence based on th
    ANEP-87 Section 2.1.6 Specifications. Every 2 elements form a pair of 
    highly orthogonal frequencies that will be encoded and sent at the same
    time. Elements are generated from the equation dot(P[i], G) % Q where is
    incremented by 1 for every 12 generated elements. The maximum length is
    1872, and packets larger than that will repeat the FH Sequence.

    :param length: desired length of the sequence
    :type length: int

    :return: FH Sequence
    :rtype: array of int
    """
    output = []

    i=0
    j=0
    k=0
    while i < length:
        output.append(int(np.dot(P[k],G[:,j]) % Q))
        if j == 11:
            j = 0
            k += 1
        else:
            j += 1
        i += 1

    return output

def Encode(input_bits):
    """
    This function takes an array of bits and applies a 1/2 rate
    covolution following IS-95 CDMA standard (TIA/EIA/IS-95, 1993)
    in accordance with the JANUS Protocol specifications

    :param input_bits: array of bits
    :type input_bits: array of bits

    :return: convoluted array
    :rtype: array of bits
    """

    global registers

    #adds an additional 8 bits with value 8 to the front
    bits = [0,0,0,0,0,0,0,0]+input_bits

    output = []

    for bit in bits:
        #generate c0
        mcount = 0 
        for i in range(len(g1)):
            if g1[i] == 1:
                if i == 0:
                    mcount += bit
                else:
                    mcount += registers[i-1]
        output.append(mcount % 2)

        #generate c1
        mcount = 0
        for i in range(len(g2)):
            if g2[i] == 1:
                if i == 0:
                    mcount += bit
                else:
                    mcount += registers[i-1]
        output.append(mcount % 2)
        
        #shift all registers
        for i in range(len(registers)-1):
            registers[i+1] = registers[i]
        #set input bit
        registers[0] = bit

    return output

def RunEncTest():
    """
    This function runs test cases for the encoder
    """
    fail_count = 0
    print("=====TESTING=====")
    for i in range(len(test_i)):
        test_set = test_i[i]
        exp_res = test_o[i]
        print(f"\nTEST INPUT:\n{test_set}")
        print(f"\nEXPECTED RESULT:\n{exp_res}")
        result = Encode(test_set)
        #trim to remove first 2 bytes(ignored by the receiver)
        del result[0:16]
        del result[16:] #only check first 2 relevant output bytes
        print(f"\nACTUAL RESULT:\n{result}")
        if exp_res == result:
            print("TEST PASSED")
        else:
            print("TEST FAILED")
            fail_count += 1
    
    if fail_count == 0:
        print("\nALL TESTS PASSED")
    else:
        print(f"\n{fail_count} TESTS FAILED")

def GetPrime(data):
    """
    This function finds the smallest prime number, D, based on the data, L, that meets
    the requirements of D^2>L and D is not a factor of L, as described in
    ANEP-87 Section 2.1.3
    """

    #default case of 144 (64 bit message because 2*(64+8)=144)
    if data == 144:
        return 13

    for prime in primes:
        if ((prime ** 2) > data) and ((data % prime) != 0):
            return prime

def Interleave(input_bits):
    """
    This function takes an input array of bits and interleaves them based on 
    ANEP-87 Section 2.1.4 specification

    :param input_bits: array of bits to interleave
    :type input_bits: array of bool

    :return: array of interleaved bits
    :rtype: array of bool
    """

    depth = GetPrime(len(input_bits))
    length = len(input_bits)
    output = []

    for i in range(len(input_bits)):
        output.append(input_bits[(i*depth) % length])

    return output


def main():
    BuildP()
    FHS = GenerateFHSequence(32)
    print(FHS)
    ini_data = test_i[0]
    print(f"Original Data:\n{ini_data}\n")
    enc_data = Encode(ini_data)
    print(f"Encoded Data:\n{enc_data}\n")
    inter_data = Interleave(enc_data)
    print(f"Interleaved Data:\n{inter_data}\n")
    return True

if __name__ == '__main__':
    if main():
        sys.exit(0)
    else:
        sys.exit(1)