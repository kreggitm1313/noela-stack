// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface IERC20Mintable {
    function mint(address to, uint256 amount) external;
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

/**
 * @title MatchResult
 * @notice Arena entry + signed win claim for Noela MVP (gasless-friendly via AA wallets).
 * @dev Backend signs (player, matchId, amount, deadline). Not production audited.
 */
contract MatchResult {
    IERC20Mintable public immutable rewardToken;
    address public owner;
    address public signer;

    mapping(address => bool) public hasEntered;
    mapping(bytes32 => bool) public claimed;
    mapping(address => uint256) public wins;

    event ArenaEntered(address indexed player, uint256 timestamp);
    event RewardClaimed(address indexed player, bytes32 indexed matchId, uint256 amount);
    event SignerUpdated(address indexed signer);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    constructor(address rewardToken_, address signer_, address owner_) {
        require(rewardToken_ != address(0) && signer_ != address(0) && owner_ != address(0), "Zero");
        rewardToken = IERC20Mintable(rewardToken_);
        signer = signer_;
        owner = owner_;
    }

    /// @notice Gasless-friendly entry stamp (no ETH needed with AA + paymaster).
    function enterArena() external {
        hasEntered[msg.sender] = true;
        emit ArenaEntered(msg.sender, block.timestamp);
    }

    /**
     * @notice Claim win reward with backend signature.
     * @param matchId Unique match id (bytes32)
     * @param amount Token amount (wei)
     * @param deadline Unix timestamp
     * @param signature EIP-191 personal_sign over digest
     */
    function claimReward(
        bytes32 matchId,
        uint256 amount,
        uint256 deadline,
        bytes calldata signature
    ) external {
        require(block.timestamp <= deadline, "Expired");
        require(!claimed[matchId], "Already claimed");
        require(amount > 0, "Zero amount");

        bytes32 digest = keccak256(
            abi.encodePacked(
                "\x19Ethereum Signed Message:\n32",
                keccak256(
                    abi.encode(block.chainid, address(this), msg.sender, matchId, amount, deadline)
                )
            )
        );

        address recovered = _recover(digest, signature);
        require(recovered == signer, "Bad signature");

        claimed[matchId] = true;
        wins[msg.sender] += 1;

        // Prefer mint if MatchResult is minter; fallback to treasury transfer
        try rewardToken.mint(msg.sender, amount) {
            // minted
        } catch {
            require(rewardToken.transfer(msg.sender, amount), "Transfer failed");
        }

        emit RewardClaimed(msg.sender, matchId, amount);
    }

    function setSigner(address newSigner) external onlyOwner {
        require(newSigner != address(0), "Zero");
        signer = newSigner;
        emit SignerUpdated(newSigner);
    }

    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Zero");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    function _recover(bytes32 digest, bytes calldata sig) internal pure returns (address) {
        require(sig.length == 65, "Sig length");
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v < 27) v += 27;
        require(v == 27 || v == 28, "Bad v");
        return ecrecover(digest, v, r, s);
    }
}
